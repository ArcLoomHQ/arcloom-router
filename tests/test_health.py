import unittest
from arcloom import Profile
from arcloom.contracts import Task, Decision, Reply, ModelFailure
from arcloom_router import Router


class Candidate:
    capabilities = ("chat",)

    def __init__(self, name):
        self.name = name

    def decide(self, context):
        return Decision(Reply(self.name))


class Health(unittest.TestCase):
    def test_cooldown_recovery_and_destination_check(self):
        now = [10]
        left, right = Candidate("a"), Candidate("b")
        router = Router([left, right], required=["chat"], failure_limit=1, cooldown=2, clock=lambda: now[0],
                        allowed=lambda task, model: model is left)
        router.record(left, ModelFailure("http_503"))
        host = Profile("test", router).build()
        stopped = host.run(Task("a", "demo"))
        self.assertEqual((stopped.status, stopped.steps), ("no_eligible_model", 0))
        now[0] += 3
        self.assertEqual(host.run(Task("a", "demo")).answer, "a")
        self.assertFalse(router._health)

    def test_rank_and_capability_filter(self):
        models = [Candidate("large"), Candidate("small")]
        self.assertFalse(Router(models, required=["vision"]).candidates(Task("a", "x")))
        router = Router(models, rank=lambda task, model: int(model.name == "large"))
        self.assertEqual(router.candidates(Task("a", "x"))[0].name, "small")
