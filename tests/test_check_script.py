from pathlib import Path
import sys

from scripts.check import frontend_preflight, pytest_command


def test_check_reports_missing_pnpm_dependencies(tmp_path, capsys):
    (tmp_path / "frontend").mkdir()

    assert frontend_preflight(tmp_path, pnpm_found=True) is False
    assert "pnpm --dir frontend install --frozen-lockfile" in capsys.readouterr().out


def test_check_reports_missing_pnpm(capsys):
    assert frontend_preflight(Path("."), pnpm_found=False) is False
    assert "pnpm is missing" in capsys.readouterr().out


def test_project_check_uses_workspace_pytest_temp_directory(tmp_path):
    temp_dir = tmp_path / ".pytest-temp-reviewer"

    command = pytest_command(temp_dir)

    assert command == [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--basetemp", str(temp_dir)]
    assert temp_dir.parent != Path.home()
