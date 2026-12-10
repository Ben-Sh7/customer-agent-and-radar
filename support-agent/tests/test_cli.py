from support_agent import cli
from support_agent.prompt import SYSTEM_PROMPT


def test_prompt_command_prints_the_default_system_prompt(capsys):
    assert cli.main(["prompt"]) == 0
    assert capsys.readouterr().out.strip() == SYSTEM_PROMPT.strip()


def test_chunks_command_shows_every_chunk_and_a_summary(capsys):
    assert cli.main(["chunks"]) == 0
    out = capsys.readouterr().out
    assert "router-r1-troubleshooting:002" in out and "Factory reset" in out
    assert "35 chunks from 9 documents" in out


def test_chunks_full_prints_the_text(capsys):
    assert cli.main(["chunks", "--full"]) == 0
    assert "Press and hold the reset button for 10 seconds" in capsys.readouterr().out


def test_chunks_reports_a_missing_folder(tmp_path, capsys):
    assert cli.main(["chunks", "--kb", str(tmp_path / "nope")]) == 2
    assert "No markdown files" in capsys.readouterr().err
