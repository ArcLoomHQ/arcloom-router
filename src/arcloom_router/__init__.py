"""Finite model routing. The runtime owns each physical attempt and context budget."""

import math
import os
from random import uniform
from threading import Lock
from time import monotonic
from urllib.parse import urlsplit

from arcloom_chat_completions import ChatModel


class Router:
    def __init__(self, models, *, long_at=None, required=(), allowed=None,
                 failure_limit=3, cooldown=30, backoff=0, rank=None, clock=monotonic):
        if type(failure_limit) is not int or failure_limit <= 0 or any(
                type(n) not in (int, float) or not math.isfinite(n) or n < 0 for n in (cooldown, backoff)):
            raise ValueError("Invalid health policy")
        self._lock = Lock()
        self._health = {}
        self.clock = clock
        self.failure_limit = failure_limit
        self.cooldown = cooldown
        self.backoff = backoff
        self.required = frozenset(required)
        self.allowed = allowed
        self.rank = rank
        self.models = tuple(models)
        if not self.models or any(not callable(getattr(model, "decide", None)) for model in self.models):
            raise ValueError("Expected a nonempty model list")
        if long_at is not None and (type(long_at) is not int or long_at <= 0 or len(self.models) < 2):
            raise ValueError("A length route needs a positive threshold and two models")
        self.long_at = long_at
        self.name = "router@1/" + "/".join(model.name for model in self.models) + f"/{long_at}"

    def candidates(self, task):
        choices = self.models
        if self.long_at is not None and len(task.request) >= self.long_at:
            choices = (self.models[1], self.models[0], *self.models[2:])
        if self.rank is not None:
            choices = sorted(choices, key=lambda model: self.rank(task, model))
        options = [m for m in choices if self.required.issubset(getattr(m, "capabilities", ()))
                   and (self.allowed is None or self.allowed(task, m))]
        with self._lock:
            return tuple(m for m in options if self._health.get(id(m), (0, 0))[1] <= self.clock())

    def delay(self, index):
        return uniform(0, min(30, self.backoff * 2 ** min(index, 10)))

    def record(self, model, error):
        with self._lock:
            if error is None:
                self._health.pop(id(model), None)
            elif self.retryable(error):
                count = self._health.get(id(model), (0, 0))[0] + 1
                until = self.clock() + self.cooldown if count >= self.failure_limit else 0
                self._health[id(model)] = (count, until)

    def retryable(self, error):
        return str(error) in {
            "first_byte_timeout", "idle_timeout", "request_timeout", "transport_error", "http_429", "http_500", "http_502", "http_503", "http_504",
        }

    def decide(self, context):
        """Direct calls only select the first route. Use Profile for managed failover."""
        choices = self.candidates(context.task)
        if not choices:
            raise ValueError("No eligible model")
        return choices[0].decide(context)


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


def route(models, long_at=None, *, backoff=0, failure_limit=3, cooldown=30, required=()):
    models = tuple(models)
    if isinstance(required, str):
        raise TypeError("Expected a collection of capabilities")
    required = frozenset(required)
    flags = {"image_input": "images", "native_tools": "native", "stream": "stream", "json": "json_mode"}
    if not any(required <= {"chat", *(key for key, flag in flags.items() if spec.get(flag) is True)}
               for spec in models):
        raise ValueError("No model supports the required capabilities")
    return Router([chat_model(**options) for options in models], long_at=long_at,
                  backoff=backoff, failure_limit=failure_limit, cooldown=cooldown, required=required)
