"""Testes da CLI que não dependem de rede."""

import pytest

from dexx_hunt.cli import main


def test_list_sites(capsys):
    assert main(["--list-sites"]) == 0
    out = capsys.readouterr().out
    assert "GitHub" in out
    assert "Total:" in out


def test_missing_username_is_usage_error(capsys):
    assert main([]) == 2


def test_invalid_username_is_rejected_before_any_request(capsys):
    assert main(["../etc/passwd"]) == 2
    assert "inválido" in capsys.readouterr().err


def test_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert "dexx-hunt" in capsys.readouterr().out
