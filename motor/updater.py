import json
import os
import subprocess
import sys
import tempfile
import threading
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional, Tuple


def _parse_ver(v: str) -> Tuple[int, ...]:
    cleaned = v.strip().lstrip("vV").split("-")[0]
    parts = []
    for p in cleaned.split("."):
        try:
            parts.append(int(p))
        except ValueError:
            parts.append(0)
    return tuple(parts) or (0,)


class Updater:
    def __init__(self, root_dir: Path) -> None:
        self.root_dir = root_dir
        self.version_file = root_dir / "version.json"
        self._lock = threading.Lock()
        self._dl_state: Dict[str, Any] = {
            "status": "idle",
            "percent": 0,
            "message": "",
            "error": None,
        }

    def read_local(self) -> Dict[str, Any]:
        if not self.version_file.is_file():
            return {
                "version": "1.0.0",
                "github_repo": "",
                "release_asset": "OkulReels_Kurulum.exe",
            }
        return json.loads(self.version_file.read_text(encoding="utf-8-sig"))

    def save_repo(self, github_repo: str) -> Dict[str, Any]:
        data = self.read_local()
        repo = github_repo.strip().strip("/")
        if repo.startswith("https://github.com/"):
            repo = repo[len("https://github.com/") :].strip("/")
        if repo.endswith(".git"):
            repo = repo[:-4]
        data["github_repo"] = repo
        self.version_file.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return data

    def check_github(self) -> Dict[str, Any]:
        local = self.read_local()
        cur_ver = local.get("version", "1.0.0")
        repo = (local.get("github_repo") or "").strip()
        asset_name = local.get("release_asset", "OkulReels_Kurulum.exe")

        if not repo:
            return {
                "configured": False,
                "current_version": cur_ver,
                "github_repo": "",
                "has_update": False,
            }

        api_url = f"https://api.github.com/repos/{repo}/releases/latest"
        req = urllib.request.Request(
            api_url,
            headers={
                "User-Agent": "OkulReelsStudyosu-Updater",
                "Accept": "application/vnd.github+json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as r:
                rel = json.loads(r.read().decode("utf-8"))
        except Exception as e:
            return {
                "configured": True,
                "current_version": cur_ver,
                "github_repo": repo,
                "has_update": False,
                "error": f"GitHub kontrol hatası: {e}",
            }

        latest_tag = str(rel.get("tag_name") or rel.get("name") or cur_ver)
        latest_ver = latest_tag.lstrip("vV")
        has_update = _parse_ver(latest_ver) > _parse_ver(cur_ver)

        assets = rel.get("assets") or []
        picked_asset = next(
            (a for a in assets if a.get("name") == asset_name),
            next((a for a in assets if str(a.get("name", "")).lower().endswith(".exe")), None),
        )

        return {
            "configured": True,
            "current_version": cur_ver,
            "github_repo": repo,
            "latest_version": latest_ver,
            "has_update": has_update,
            "release_notes": rel.get("body") or "",
            "html_url": rel.get("html_url") or "",
            "download_url": picked_asset.get("browser_download_url") if picked_asset else None,
            "asset_size_mb": round((picked_asset.get("size", 0) or 0) / 1048576, 1)
            if picked_asset
            else 0,
        }

    def get_download_state(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._dl_state)

    def start_download_and_install(self, download_url: str) -> Dict[str, Any]:
        with self._lock:
            if self._dl_state["status"] == "downloading":
                return dict(self._dl_state)
            self._dl_state = {
                "status": "downloading",
                "percent": 0,
                "message": "Güncelleme indiriliyor...",
                "error": None,
            }

        t = threading.Thread(
            target=self._download_worker, args=(download_url,), daemon=True
        )
        t.start()
        return self.get_download_state()

    def _download_worker(self, download_url: str) -> None:
        dest = Path(tempfile.gettempdir()) / "OkulReels_Kurulum_Update.exe"
        try:
            req = urllib.request.Request(
                download_url, headers={"User-Agent": "OkulReelsStudyosu-Updater"}
            )
            with urllib.request.urlopen(req, timeout=60) as resp:
                total = int(resp.headers.get("Content-Length") or 0)
                downloaded = 0
                with dest.open("wb") as f:
                    while True:
                        chunk = resp.read(256 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
                        downloaded += len(chunk)
                        pct = int(round((downloaded / total) * 100)) if total > 0 else 50
                        with self._lock:
                            self._dl_state["percent"] = min(99, pct)
                            self._dl_state["message"] = (
                                f"İndiriliyor... %{pct} ({downloaded / 1048576:.1f} MB)"
                            )

            with self._lock:
                self._dl_state["status"] = "installing"
                self._dl_state["percent"] = 100
                self._dl_state["message"] = "Kurulum başlatılıyor, uygulama yeniden açılacak..."

            # Launch silent Inno Setup upgrade + relaunch app after upgrade
            if getattr(sys, "frozen", False):
                exe_path = str(Path(sys.executable).resolve())
                ps_cmd = (
                    f"Start-Sleep -Seconds 1; "
                    f"Start-Process -FilePath '{dest}' -ArgumentList '/SILENT','/CLOSEAPPLICATIONS' -Wait; "
                    f"Start-Process -FilePath '{exe_path}'"
                )
            else:
                ps_cmd = (
                    f"Start-Sleep -Seconds 1; "
                    f"Start-Process -FilePath '{dest}' -ArgumentList '/SILENT','/CLOSEAPPLICATIONS'"
                )

            subprocess.Popen(
                ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_cmd],
                creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
                if os.name == "nt"
                else 0,
            )

            threading.Timer(1.2, lambda: os._exit(0)).start()
        except Exception as e:
            with self._lock:
                self._dl_state["status"] = "failed"
                self._dl_state["error"] = str(e)
                self._dl_state["message"] = f"İndirme hatası: {e}"
