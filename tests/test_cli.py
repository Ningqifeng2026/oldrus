import json

import pytest

from oldrus import __version__
from oldrus.cli import main


def test_cli_info(capsys):
    assert main(["info"]) == 0
    out = capsys.readouterr().out
    assert "oldrus %s" % __version__ in out
    assert "M0" in out


def test_cli_features(capsys):
    assert main(["features"]) == 0
    out = capsys.readouterr().out
    assert "Case" in out and "VerbForm" in out
    assert "demo:" not in out


def test_cli_features_demo(capsys):
    assert main(["features", "--demo"]) == 0
    out = capsys.readouterr().out
    demo_line = [line for line in out.splitlines() if line.startswith("demo:")][0]
    payload = json.loads(demo_line.split("demo:", 1)[1])
    assert payload == {"Case": "Nom", "Number": "Sing", "Gender": "Fem"}


def test_cli_no_args_prints_help(capsys):
    assert main([]) == 0
    assert "usage:" in capsys.readouterr().out


def test_cli_version(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    assert "oldrus %s" % __version__ in capsys.readouterr().out
