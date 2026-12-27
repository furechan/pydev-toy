from subprocess import CompletedProcess

import pytest
from click.testing import CliRunner

import pydev
from pydev import program, utils


def test_import():
    assert pydev is not None


@pytest.mark.parametrize(
    "args, build_status, upload_status, expected_steps, expected_version",
    [
        (["build"], 7, 0, ["build"], "1.2.3"),
        (["publish"], 0, 13, ["upload"], "1.2.3"),
        (["build", "publish"], 7, 0, ["build"], "1.2.3"),
        (["release"], 7, 0, ["build"], "1.2.3"),
        (["release"], 0, 13, ["build", "upload"], "1.2.3"),
        (["release"], 0, 0, ["build", "upload"], "1.2.4.dev0"),
    ],
)
def test_release_steps(
    tmp_path, monkeypatch, args, build_status, upload_status, expected_steps, expected_version
):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nversion = "1.2.3"\n[tool.pydev]\nallow-publish = true\n'
    )
    monkeypatch.setattr(utils, "project_root", lambda strict=False: tmp_path)
    monkeypatch.setattr(program.clean, "callback", lambda: None)
    steps = []

    def run(command, **kwargs):
        if " -m build " in command:
            steps.append("build")
            return CompletedProcess(command, build_status)
        if " -mtwine upload " in command:
            steps.append("upload")
            return CompletedProcess(command, upload_status)
        raise AssertionError(f"Unexpected command: {command}")

    monkeypatch.setattr(utils.subprocess, "run", run)
    result = CliRunner().invoke(pydev.main, args)

    assert result.exit_code == (build_status or upload_status)
    assert steps == expected_steps
    assert utils.query_config("project.version") == expected_version
