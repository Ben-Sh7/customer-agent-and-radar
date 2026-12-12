"""Conversations of the chat page, kept on the server.

Keeping them here rather than in the browser means the model sees its own earlier tool calls and
their results (with only the text it cannot tell that an action really happened), the fake store
remembers what was done during the conversation, and the page cannot forge earlier turns.
"""

from __future__ import annotations

import secrets
import threading
from collections import OrderedDict
from dataclasses import dataclass, field

from support_agent.store import Store

MAX_CONVERSATIONS = 50  # the least recently used one is dropped
MAX_TURNS = 12  # then the customer starts a new chat; history is never edited or trimmed


@dataclass
class Conversation:
    store: Store = field(default_factory=Store.default)
    messages: list[dict] = field(default_factory=list)
    turns: int = 0
    lock: threading.Lock = field(default_factory=threading.Lock)


class Conversations:
    def __init__(self) -> None:
        self._items: OrderedDict[str, Conversation] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, key: str) -> Conversation | None:
        with self._lock:
            conversation = self._items.get(key)
            if conversation is not None:
                self._items.move_to_end(key)
            return conversation

    def add(self, conversation: Conversation) -> str:
        key = secrets.token_urlsafe(18)
        with self._lock:
            self._items[key] = conversation
            while len(self._items) > MAX_CONVERSATIONS:
                self._items.popitem(last=False)
        return key
