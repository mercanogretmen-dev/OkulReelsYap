import json
import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path


def _get_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _port_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def _ensure_streams(log_path: Path) -> None:
    if sys.stdout is None:
        sys.stdout = open(log_path, "a", encoding="utf-8", buffering=1)
    if sys.stderr is None:
        sys.stderr = sys.stdout


def main() -> None:
    base_dir = _get_base_dir()
    os.chdir(base_dir)

    # Ensure embedded bin/ (ffmpeg.exe, ffprobe.exe) is on PATH
    bin_dir = base_dir / "bin"
    if bin_dir.is_dir():
        os.environ["PATH"] = f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"

    # Worker subprocess mode (invoked by JobRunner when frozen)
    if len(sys.argv) >= 3 and sys.argv[1] == "--worker":
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")
        from motor.worker import run_job

        params_path = Path(sys.argv[2])
        params_data = json.loads(params_path.read_text(encoding="utf-8"))
        result_path = run_job(params_data)
        print(f"RESULT:{result_path.resolve()}", flush=True)
        return

    _ensure_streams(base_dir / "studio.log")
    port = 8000
    host = "0.0.0.0" if "--ag" in sys.argv else "127.0.0.1"
    url = f"http://localhost:{port}"

    if _port_open("127.0.0.1", port):
        webbrowser.open(url)
        return

    def _open_when_ready() -> None:
        for _ in range(40):
            if _port_open("127.0.0.1", port):
                webbrowser.open(url)
                return
            time.sleep(0.25)
        webbrowser.open(url)

    threading.Thread(target=_open_when_ready, daemon=True).start()

    import uvicorn
    from web.backend.app import app

    uvicorn.run(app, host=host, port=port, log_level="warning")


if __name__ == "__main__":
    main()
