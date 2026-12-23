"""Store a small recent-history window for each browser conversation."""

from dataclasses import dataclass, field
from secrets import token_urlsafe
from threading import Lock
from time import monotonic

HISTORY_MESSAGES = 10
MAX_SESSIONS = 100
IDLE_SECONDS = 3600


@dataclass
class Conversation:
    messages: list[dict] = field(default_factory=list)
    context: dict = field(default_factory=dict)
    model: str = "auto"
    touched: float = field(default_factory=monotonic)
    lock: Lock = field(default_factory=Lock)

    def remember(self, user, reply):
        self.messages.extend([
            {"role": "user", "content": user},
            {"role": "assistant", "content": reply["answer"], "evidence": reply["evidence"],
             "mode": reply["mode"], "fallback": reply["fallback"]},
        ])
        self.context = reply["context"]
        del self.messages[:-HISTORY_MESSAGES]


sessions: dict[str, Conversation] = {}
sessions_lock = Lock()


def open_conversation(token, *, reset=False):
    with sessions_lock:
        now = monotonic()
        for expired in [key for key, chat in sessions.items() if now - chat.touched >= IDLE_SECONDS]:
            del sessions[expired]
        if reset:
            sessions.pop(token, None)
        elif token in sessions:
            sessions[token].touched = now
            return token, sessions[token]
        if len(sessions) >= MAX_SESSIONS:
            oldest = min(sessions, key=lambda key: sessions[key].touched)
            del sessions[oldest]
        token = token_urlsafe(32)
        sessions[token] = Conversation()
        return token, sessions[token]
