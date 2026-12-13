"""Run only when an approved, metered model endpoint is configured."""

import os
from dataclasses import replace

from arcloom import RunControl
from arcloom.contracts import Limits, Task
from arcloom_context import ContextPipeline
from arcloom_router import chat_model
from arcloom_shipping import REQUIRE_TRACKING, SHIPPING_PROFILE


def main():
    model = chat_model("https://api.deepseek.com", os.getenv("ARCLOOM_MODEL", "deepseek-flash"),
                       key_env="DEEPSEEK_API_KEY", timeout=25, stream=True,
                       json_mode=True, thinking="disabled")
    task = Task("synthetic-shipment", "Where is ORD-1001?",
                "Use track_order exactly once with order_id ORD-1001. Then reply with the order "
                "number and the exact status in English. Return only the required JSON action.")
    profile = replace(SHIPPING_PROFILE, model=model, limits=Limits(steps=3, tool_actions=2),
                      finish_checks=(REQUIRE_TRACKING,),
                      context_policy=ContextPipeline(limit=8192, reserve_output=256))
    events, parts = [], []
    result = profile.build(events.append).run(task, control=RunControl(timeout=55, on_delta=parts.append))
    print(model.name, result.status, result.steps, result.tool_calls, len(parts))
    for event in events:
        if event.kind in ("model_decided", "model_failed"):
            print(event.kind, event.details)
    print(result.state.history, result.answer)
    assert result.status == "completed" and result.tool_calls == 1
    assert result.state.history[0].result["status"] == "in transit"
    assert "in transit" in result.answer.lower()


if __name__ == "__main__":
    main()
