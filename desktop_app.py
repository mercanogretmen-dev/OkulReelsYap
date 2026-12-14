import json
import os
import shutil
import socket
import subprocess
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


def _open_app_browser_fallback(url: str) -> None:
    """Open Edge/Chrome in borderless --app window mode, or default browser as last resort."""
    candidates = [
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        candidates.append(str(Path(local_app) / "Google" / "Chrome" / "Application" / "chrome.exe"))

    for exe in candidates:
        if exe and Path(exe).is_file():
            try:
                subprocess.Popen([exe, f"--app={url}"])
                return
            except Exception:
                pass
    webbrowser.open(url)


def _launch_native_window(url: str) -> bool:
    """Open the studio inside a native Windows WebView2 desktop window."""
    try:
        import webview

        webview.create_window(
            "Okul Reels Stüdyosu",
            url,
            width=1360,
            height=880,
            min_size=(1024, 700),
        )
        webview.start()
        return True
    except Exception as exc:
        print(f"Native window fallback: {exc}", flush=True)
        return False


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
        if not _launch_native_window(url):
            _open_app_browser_fallback(url)
        return

    import uvicorn
    from web.backend.app import app

    server = uvicorn.Server(uvicorn.Config(app, host=host, port=port, log_level="warning"))
    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()

    for _ in range(40):
        if _port_open("127.0.0.1", port):
            break
        time.sleep(0.25)

    if _launch_native_window(url):
        server.should_exit = True
        server_thread.join(timeout=3)
    else:
        _open_app_browser_fallback(url)
        server_thread.join()


if __name__ == "__main__":
    main()
