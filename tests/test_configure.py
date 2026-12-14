import unittest
from unittest.mock import patch

from arcloom.contracts import Task
from arcloom_router import route


class Capabilities(unittest.TestCase):
    def test_no_single_client_supports_both(self):
        with patch("arcloom_router.chat_model") as client:
            with self.assertRaisesRegex(ValueError, "capabilities"):
                route([dict(images=True), dict(stream=True)], required=["stream", "image_input"])
            client.assert_not_called()

    def test_runtime_receives_only_matching_clients(self):
        def spec(name, **options):
            return dict(base_url="https://example.invalid", model=name, **options)

        router = route([spec("a"), spec("b", stream=True, native=True)], required=["native_tools", "stream"])
        self.assertEqual(router.candidates(Task("id", "test")), (router.models[1],))
