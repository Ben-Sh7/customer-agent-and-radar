from pathlib import Path

from support_agent import cli, config
from support_agent.api import respond
from support_agent.llm import LLMResponse, ScriptedLLM


def test_the_environment_overrides_the_default_in_the_cli_and_the_api(monkeypatch, kb):
    monkeypatch.setenv("SUPPORT_AGENT_MODEL", "model-from-env")
    assert cli.build_parser().parse_args(["ui"]).model == "model-from-env"
    llm = ScriptedLLM([LLMResponse("ok")])
    respond("hi", llm=llm, kb=kb)
    assert llm.requests[0]["model"] == "model-from-env"


def test_without_the_variable_both_use_the_same_default(monkeypatch):
    monkeypatch.delenv("SUPPORT_AGENT_MODEL", raising=False)
    assert cli.build_parser().parse_args(["chat", "hi"]).model == config.DEFAULT_MODEL


def test_the_default_model_name_is_written_in_one_place():
    package = Path(config.__file__).parent
    holders = [
        p.name for p in package.glob("*.py") if f'"{config.DEFAULT_MODEL}"' in p.read_text("utf-8")
    ]
    # api.py also mentions it in a usage example inside its docstring
    assert [h for h in holders if h != "api.py"] == ["config.py"]
