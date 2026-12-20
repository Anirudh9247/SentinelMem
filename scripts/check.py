"""Run the Python and frontend checks from any platform."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def pytest_command(basetemp: str | Path) -> list[str]:
    return [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--basetemp", str(basetemp)]


def frontend_preflight(root: Path, pnpm_found: bool) -> bool:
    if not pnpm_found:
        print("pnpm is missing. Install pnpm 9 or newer, then rerun this check.")
        return False
    vite_paths = [
        root / "frontend" / "node_modules" / ".bin" / name
        for name in ("vite", "vite.cmd", "vite.exe")
    ]
    if not any(path.exists() for path in vite_paths):
        print(
            "Frontend pnpm dependencies are missing. Run "
            "'pnpm --dir frontend install --frozen-lockfile' from the repository root, "
            "then rerun this check."
        )
        return False
    return True


def main() -> int:
    pnpm = os.environ.get("SENTINELMEM_PNPM") or shutil.which("pnpm")
    if not frontend_preflight(ROOT, bool(pnpm)):
        return 1

    with tempfile.TemporaryDirectory(prefix=".pytest-temp-", dir=ROOT) as pytest_basetemp:
        commands = [
            ("Python tests", pytest_command(pytest_basetemp)),
            ("Ruff", [sys.executable, "-m", "ruff", "check", "src", "tests", "scripts"]),
            ("Frontend build", [pnpm, "--dir", "frontend", "run", "build"]),
        ]
        for label, command in commands:
            print(f"\n== {label} ==", flush=True)
            try:
                result = subprocess.run(command, cwd=ROOT, check=False)
            except OSError as exc:
                print(f"Could not start {label}: {exc}")
                return 1
            if result.returncode:
                print(f"{label} failed with exit code {result.returncode}")
                return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
