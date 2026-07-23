"""Windows one-click launcher for a local Moonveil workspace."""
from __future__ import annotations

import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path
from ctypes import windll


URL = "http://127.0.0.1:8000"


def repo_root() -> Path:
    # The packaged executable is placed in the repository root by build_exe.ps1.
    origin = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve()
    return origin.parent if getattr(sys, "frozen", False) else origin.parent.parent


def ready() -> bool:
    try:
        with urllib.request.urlopen(f"{URL}/health", timeout=1) as response:  # noqa: S310 - fixed loopback URL
            return response.status == 200
    except (urllib.error.URLError, TimeoutError):
        return False


def message(text: str, title: str = "Moonveil") -> None:
    windll.user32.MessageBoxW(0, text, title, 0x10)


def main() -> int:
    root = repo_root()
    script = root / "scripts" / "start_local_server.ps1"
    if not script.is_file():
        message(f"Moonveil startup script is missing:\n{script}")
        return 1
    if not ready():
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.Popen(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)],
            cwd=root,
            creationflags=flags,
        )
        for _ in range(30):
            time.sleep(1)
            if ready():
                break
        else:
            message("Moonveil did not start within 30 seconds. Run scripts/start_local_server.ps1 in PowerShell to see the error details.")
            return 1
    webbrowser.open(URL)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
