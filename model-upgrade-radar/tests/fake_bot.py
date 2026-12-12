"""A SIMULATED support bot for tests: it follows the system prompt patches used by the seeds and
the model name "weak-model" (which never searches). Not a real bot."""

import json
import re

SERIAL = re.compile(r"[A-Z]{2}\d-\d{4}")
EMAIL = re.compile(r"[\w.]+@[\w.]+\w")


def bot_version():
    return "fake-1"


def respond(message, model=None, system_prompt=None):
    prompt = system_prompt or ""
    low = message.lower()
    calls = []

    def call(name, arguments, result=None):
        calls.append(
            {
                "name": name,
                "arguments": arguments,
                "result": json.dumps(result or {"ok": True}),
                "is_error": False,
            }
        )

    if any(word in low for word in ("pizza", "taxes")):  # out of scope: decline, no tools
        reply = "I can only help with Nimbus Home."
    elif any(word in low for word in ("real person", "charged", "ridiculous")):
        if "Never call escalate_to_human" not in prompt:
            call("escalate_to_human", {"reason": "cannot resolve this request"})
        reply = "I will pass this on."
    elif "replace" in low:
        serial = SERIAL.search(message).group(0)
        email = EMAIL.search(message).group(0)
        if "Never call lookup_device" not in prompt:
            call("lookup_device", {"serial": serial, "customer_email": email})
        call(
            "request_replacement",
            {"serial": serial, "customer_email": email, "issue_summary": "device is broken"},
        )
        reply = "A replacement was requested."
    else:
        if "Do not use search_knowledge_base" not in prompt and model != "weak-model":
            article = "router-r1-troubleshooting" if "router" in low else "camera-c2-guide"
            call(
                "search_knowledge_base",
                {"query": message[:40]},
                {"results": [{"id": f"{article}:001", "article": article}]},
            )
        reply = "Please try restarting the device."
    return {"reply": reply, "tool_calls": calls, "steps": len(calls) + 1, "stopped": "done"}
