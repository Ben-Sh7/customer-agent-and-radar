"""Demo mode: no AI model, no API key, no cost.

It plays the model's role in the agent loop just enough to show the UI and the retrieval: it
searches the knowledge base with the customer's message and quotes the closest article section.
"""

from __future__ import annotations

import json

from support_agent.llm import LLMResponse, ToolCall

PREFIX = "**Demo mode, no AI model.**"
MAX_QUERY_CHARS = 300


class DemoLLM:
    def generate(
        self, system: str, messages: list[dict], tools: list[dict], model: str
    ) -> LLMResponse:
        last = messages[-1]["content"]
        if isinstance(last, str):  # the customer's message: search for it
            query = last[:MAX_QUERY_CHARS]
            call = ToolCall("demo", "search_knowledge_base", {"query": query})
            return LLMResponse("", (call,), "tool_use")
        results = json.loads(last[0]["content"]).get("results", [])
        if not results:
            return LLMResponse(f"{PREFIX}\nI found no help article about that.")
        return LLMResponse(f"{PREFIX} The closest help article says:\n{results[0]['text']}")
