"""Finite model routing. The runtime owns each physical attempt and context budget."""

import math
import os
from urllib.parse import urlsplit

from arcloom_chat_completions import ChatModel


class Router:
    def __init__(self, models, *, long_at=None):
        self.models = tuple(models)
        if not self.models or any(not callable(getattr(model, "decide", None)) for model in self.models):
            raise ValueError("Expected a nonempty model list")
        if long_at is not None and (type(long_at) is not int or long_at <= 0 or len(self.models) < 2):
            raise ValueError("A length route needs a positive threshold and two models")
        self.long_at = long_at
        self.name = "router@1/" + "/".join(model.name for model in self.models) + f"/{long_at}"

    def candidates(self, task):
        if self.long_at is not None and len(task.request) >= self.long_at:
            return (self.models[1], self.models[0], *self.models[2:])
        return self.models

    def retryable(self, error):
        return str(error) in {
            "request_timeout", "transport_error", "http_429", "http_500", "http_502", "http_503", "http_504",
        }

    def decide(self, context):
        """Direct calls only select the first route. Use Profile for managed failover."""
        return self.candidates(context.task)[0].decide(context)


def chat_model(base_url, model, *, key_env=None, timeout=30, **options):
    url = urlsplit(base_url)
    if (url.scheme not in ("http", "https") or not url.hostname or url.username is not None
            or url.password is not None or url.query or url.fragment):
        raise ValueError("Invalid model endpoint")
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Invalid model timeout")
    if key_env and url.scheme != "https" and url.hostname not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("Use HTTPS for remote credentials")
    key = os.environ.get(key_env) if key_env else ""
    if key_env and not key:
        raise ValueError("Model credential is missing")
    return ChatModel(base_url, model, key, timeout, **options)


def route(models, long_at=None):
    return Router([chat_model(**options) for options in models], long_at=long_at)
