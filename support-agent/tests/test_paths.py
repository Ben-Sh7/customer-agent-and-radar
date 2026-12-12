from support_agent import cli, config


def test_defaults_do_not_depend_on_the_current_folder(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("SUPPORT_AGENT_KB_DB", raising=False)
    monkeypatch.chdir(tmp_path)
    args = cli.build_parser().parse_args(["ingest"])
    assert args.kb == config.KB_SOURCE_DIR and args.kb_db == config.PROJECT_DIR / ".kb_db"
    assert cli.main(["chunks"]) == 0  # finds the articles from an unrelated folder
    assert "documents" in capsys.readouterr().out
    assert list(tmp_path.iterdir()) == []  # and leaves nothing behind there


def test_the_database_folder_can_be_moved(tmp_path, monkeypatch):
    monkeypatch.setenv("SUPPORT_AGENT_KB_DB", str(tmp_path / "db"))
    assert config.default_kb_db() == tmp_path / "db"
