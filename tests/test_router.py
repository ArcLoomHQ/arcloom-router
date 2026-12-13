import unittest
from unittest.mock import patch

from arcloom import Profile
from arcloom.contracts import Decision, ModelFailure, Reply, Task
from arcloom_router import Router, chat_model


class Backend:
    def __init__(self, name, code=None):
        self.name = name
        self.code = code

    def decide(self, context):
        if self.code:
            raise ModelFailure(self.code)
        return Decision(Reply(self.name))


class RouteTests(unittest.TestCase):
    def test_length_and_transient_failover(self):
        route = Router([Backend("small", "http_503"), Backend("large")], long_at=4)
        for query, count in (("hi", 2), ("long", 1)):
            events = []
            result = Profile("demo", route).build(events.append).run(Task("id", query))
            self.assertEqual((result.answer, result.steps), ("large", count))
            self.assertEqual(sum(e.kind == "model_fallback" for e in events), count - 1)

    def test_do_not_retry_authentication_or_invalid_actions(self):
        for failure in ("http_401", "invalid_action", "invalid_stream"):
            route = Router([Backend("one", failure), Backend("two")])
            result = Profile("demo", route).build().run(Task("id", "test"))
            self.assertEqual((result.status, result.steps), ("model_error", 1))

    def test_missing_key_and_invalid_endpoint(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(ValueError):
                chat_model("https://example.test", "test", key_env="MISSING")
            with self.assertRaises(ValueError):
                chat_model("https://a:b@example.test", "test")
