from pathlib import Path

from scripts.check import frontend_preflight


def test_check_reports_missing_pnpm_dependencies(tmp_path, capsys):
    (tmp_path / "frontend").mkdir()

    assert frontend_preflight(tmp_path, pnpm_found=True) is False
    assert "pnpm --dir frontend install --frozen-lockfile" in capsys.readouterr().out


def test_check_reports_missing_pnpm(capsys):
    assert frontend_preflight(Path("."), pnpm_found=False) is False
    assert "pnpm is missing" in capsys.readouterr().out
