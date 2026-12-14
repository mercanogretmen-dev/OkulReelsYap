import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional


class JobRunner:
    """Manages background render subprocesses with live progress and Windows tree cancellation."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._procs: Dict[str, subprocess.Popen] = {}

    def start_job(self, params: Dict[str, Any]) -> Dict[str, Any]:
        job_id = uuid.uuid4().hex[:10]
        params_file = Path(tempfile.gettempdir()) / f"reels_job_{job_id}.json"
        params_file.write_text(json.dumps(params, ensure_ascii=False, indent=2), encoding="utf-8")

        job_state: Dict[str, Any] = {
            "job_id": job_id,
            "status": "running",
            "percent": 2,
            "step": 1,
            "total_steps": 5,
            "message": "Render başlatılıyor...",
            "logs": [],
            "started_at": time.time(),
            "finished_at": None,
            "output_file": None,
            "is_draft": bool(params.get("is_draft", False)),
            "baslik": params.get("baslik", ""),
            "alt_baslik": params.get("alt_baslik", ""),
            "konu": params.get("konu", ""),
            "error": None,
        }

        with self._lock:
            self._jobs[job_id] = job_state

        env = {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
        if getattr(sys, "frozen", False):
            cmd = [sys.executable, "--worker", str(params_file)]
        else:
            cmd = [sys.executable, "-u", "-m", "motor.worker", str(params_file)]

        popen_kwargs: Dict[str, Any] = {
            "stdout": subprocess.PIPE,
            "stderr": subprocess.STDOUT,
            "text": True,
            "encoding": "utf-8",
            "errors": "replace",
            "bufsize": 1,
            "env": env,
        }
        if os.name == "nt":
            popen_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

        proc = subprocess.Popen(cmd, **popen_kwargs)
        with self._lock:
            self._procs[job_id] = proc

        t = threading.Thread(
            target=self._watch_process,
            args=(job_id, proc, params_file),
            daemon=True,
        )
        t.start()
        return self.get_job(job_id) or job_state

    def _watch_process(
        self, job_id: str, proc: subprocess.Popen, params_file: Path
    ) -> None:
        try:
            assert proc.stdout is not None
            for raw_line in proc.stdout:
                line = raw_line.rstrip("\r\n")
                if not line:
                    continue
                with self._lock:
                    job = self._jobs[job_id]
                    if line.startswith("PROGRESS:"):
                        try:
                            data = json.loads(line[9:])
                            job["percent"] = data.get("percent", job["percent"])
                            job["step"] = data.get("step", job["step"])
                            job["total_steps"] = data.get("total_steps", job["total_steps"])
                            job["message"] = data.get("message", job["message"])
                            job["logs"].append(f"[{job['percent']}%] {job['message']}")
                        except Exception:
                            job["logs"].append(line)
                    elif line.startswith("RESULT:"):
                        out_p = Path(line[7:].strip())
                        job["output_file"] = out_p.name
                    else:
                        job["logs"].append(line)
                    if len(job["logs"]) > 200:
                        job["logs"] = job["logs"][-200:]

            rc = proc.wait()
            with self._lock:
                job = self._jobs[job_id]
                job["finished_at"] = time.time()
                if job["status"] == "cancelled":
                    return
                if rc == 0 and job.get("output_file"):
                    job["status"] = "completed"
                    job["percent"] = 100
                else:
                    job["status"] = "failed"
                    last_err = job["logs"][-1] if job["logs"] else f"Çıkış kodu: {rc}"
                    job["error"] = last_err
                    job["message"] = f"Hata: {last_err}"
        finally:
            with self._lock:
                self._procs.pop(job_id, None)
            try:
                if params_file.exists():
                    params_file.unlink()
            except Exception:
                pass

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            copy_job = dict(job)
            copy_job["logs"] = list(job["logs"])
            end_t = job["finished_at"] or time.time()
            copy_job["elapsed_sec"] = round(max(0.0, end_t - job["started_at"]), 1)
            return copy_job

    def cancel_job(self, job_id: str) -> bool:
        with self._lock:
            job = self._jobs.get(job_id)
            proc = self._procs.get(job_id)
            if not job or not proc:
                return False
            job["status"] = "cancelled"
            job["message"] = "Kullanıcı tarafından iptal edildi."
            job["finished_at"] = time.time()

        try:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                    capture_output=True,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
            else:
                proc.terminate()
            return True
        except Exception:
            return False


job_runner = JobRunner()
