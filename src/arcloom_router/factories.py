from arcloom_config import Factory
from . import chat_model, route

chat = Factory("model", "1", chat_model)
routed_chat = Factory("model", "1", route)
