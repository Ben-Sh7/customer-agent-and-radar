import json

from support_agent.kb import HashingEmbedder, KnowledgeBase, chunk_markdown
from support_agent.store import Store
from support_agent.tools import (
    MAX_ARG_CHARS,
    MAX_RESULT_TEXT_CHARS,
    NO_MATCH,
    ToolContext,
    execute_tool,
)


def call(ctx, name, **args):
    outcome = execute_tool(ctx, name, args)
    return outcome, json.loads(outcome.content)


def ctx(kb=None):
    return ToolContext(Store.default(), kb)


DANA = {"serial": "NR1-1001", "customer_email": "dana@example.com"}  # in warranty
OMAR = {"serial": "NC2-2002", "customer_email": "omar@example.com"}  # warranty expired
SHIRA = {"serial": "NC2-6006", "customer_email": "shira@example.com"}  # already replaced


def test_lookup_requires_matching_email_and_hides_existence():
    c = ctx()
    ok, data = call(c, "lookup_device", **DANA)
    assert not ok.is_error and data["model"] == "Nimbus Router R1"
    wrong, d1 = call(c, "lookup_device", serial="NR1-1001", customer_email="x@example.com")
    missing, d2 = call(c, "lookup_device", serial="ZZZ-0000", customer_email="dana@example.com")
    assert wrong.is_error and missing.is_error
    assert d1 == d2 == {"error": NO_MATCH}  # cannot tell "exists but not yours" from "missing"


def test_lookup_is_case_insensitive_for_serial_and_email():
    _, data = call(ctx(), "lookup_device", serial=" nr1-1001 ", customer_email="DANA@Example.com")
    assert data["serial"] == "NR1-1001"


def test_warranty_status_is_computed_from_the_purchase_age():
    c = ctx()
    _, active = call(c, "lookup_device", **DANA)
    _, expired = call(c, "lookup_device", **OMAR)
    _, ending = call(c, "lookup_device", serial="NR1-4004", customer_email="noa@example.com")
    assert (active["warranty_active"], active["warranty_days_left"]) == (True, 530)
    assert (expired["warranty_active"], expired["warranty_days_left"]) == (False, 0)
    assert (ending["warranty_active"], ending["warranty_days_left"]) == (True, 30)


def test_replacement_succeeds_once_and_is_recorded():
    c = ctx()
    first, data = call(c, "request_replacement", **DANA, issue_summary="red LED, reset failed")
    assert not first.is_error and data["rma"] == "RMA001"
    assert c.store.replacements == [("NR1-1001", "red LED, reset failed")]
    second, _ = call(c, "request_replacement", **DANA, issue_summary="again")
    assert second.is_error and len(c.store.replacements) == 1  # no second replacement


def test_replacement_is_enforced_in_code_even_if_the_model_skips_the_lookup():
    c = ctx()
    for args in (OMAR, SHIRA, {**DANA, "customer_email": "someone-else@example.com"}):
        outcome, _ = call(c, "request_replacement", **args, issue_summary="please")
        assert outcome.is_error
    assert c.store.replacements == []


def test_escalation_creates_tickets():
    c = ctx()
    _, first = call(c, "escalate_to_human", reason="angry customer")
    _, second = call(c, "escalate_to_human", reason="no article")
    assert (first["ticket"], second["ticket"]) == ("T001", "T002")


def test_untrusted_tool_calls_are_rejected():
    c = ctx()
    assert execute_tool(c, "delete_everything", {}).is_error
    assert execute_tool(c, "lookup_device", "not a dict").is_error
    assert execute_tool(c, "lookup_device", {"serial": "NR1-1001"}).is_error
    assert execute_tool(c, "lookup_device", {"serial": 5, "customer_email": "a@b.c"}).is_error
    long = "x" * (MAX_ARG_CHARS + 1)
    assert execute_tool(c, "escalate_to_human", {"reason": long}).is_error
    assert execute_tool(c, "search_knowledge_base", {"query": long}).is_error
    assert c.store.escalations == []


# ----------------------------------------------------------------- RAG tool


def test_search_returns_articles_marked_as_reference_data(kb):
    _, data = call(ctx(kb), "search_knowledge_base", query="router factory reset hold button")
    assert "reference material" in data["note"]
    top = data["results"][0]
    assert top["article"] == "Nimbus Router R1 troubleshooting"
    assert set(top) == {"id", "article", "section", "text", "distance"}


def test_search_without_a_knowledge_base_is_an_error():
    outcome, _ = call(ctx(None), "search_knowledge_base", query="router")
    assert outcome.is_error


def test_search_with_no_relevant_result_tells_the_model_not_to_guess(tmp_path):
    empty = KnowledgeBase(tmp_path, HashingEmbedder())
    outcome, data = call(ctx(empty), "search_knowledge_base", query="router reset")
    assert not outcome.is_error
    assert data["results"] == [] and "Do not guess" in data["note"]


def test_long_article_text_is_truncated_in_tool_results(tmp_path):
    big = "# Big\n\n## Section\n" + ("router " * 400)
    db = KnowledgeBase(tmp_path, HashingEmbedder())
    db.ingest(chunk_markdown("big", big, max_chars=5000, overlap=0))
    _, data = call(ctx(db), "search_knowledge_base", query="router")
    assert len(data["results"][0]["text"]) <= MAX_RESULT_TEXT_CHARS
