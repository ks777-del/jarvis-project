from ai import ask_ai
from chat_memory import append_turn


class JarvisAgent:
    def __init__(self, root_dir):
        self.root_dir = root_dir

    def handle(self, user_text, stream=False):
        response = ask_ai(user_text)
        if response:
            append_turn("user", user_text)
            append_turn("assistant", response)
        return response
