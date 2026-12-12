from pathlib import Path

from support_agent import cli
from support_agent.kb import load_chunks
from support_agent.prompt import SYSTEM_PROMPT


def test_prompt_command_prints_the_default_system_prompt(capsys):
    assert cli.main(["prompt"]) == 0
    assert capsys.readouterr().out.strip() == SYSTEM_PROMPT.strip()


def test_chunks_command_shows_every_chunk_and_a_summary(capsys):
    assert cli.main(["chunks"]) == 0
    out = capsys.readouterr().out
    assert "router-r1-troubleshooting:002" in out and "Factory reset" in out
    chunks = load_chunks(Path("knowledge_base"))
    assert f"{len(chunks)} chunks from {len({c.doc_id for c in chunks})} documents" in out


def test_chunks_full_prints_the_text(capsys):
    assert cli.main(["chunks", "--full"]) == 0
    assert "Press and hold the reset button for 10 seconds" in capsys.readouterr().out


def test_chunks_reports_a_missing_folder(tmp_path, capsys):
    assert cli.main(["chunks", "--kb", str(tmp_path / "nope")]) == 2
    assert "No markdown files" in capsys.readouterr().err
