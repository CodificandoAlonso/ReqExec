import pytest

from reqexec.cli import main


@pytest.mark.req("RF-09")
def test_demo_writes_report(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert main(["demo"]) == 0
    out = capsys.readouterr().out
    assert "REQ-OP-001" in out and "Subconjunto mínimo en conflicto" in out
    assert "REQ-SAF-002" in (tmp_path / "build" / "report.html").read_text()


def test_formalize(capsys):
    assert main(["formalize", "No se puede cargar durante la misión."]) == 0
    assert "ACTION_PROHIBITION" in capsys.readouterr().out
