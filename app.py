"""
StreamZop-lite — Free 24/7 YouTube loop streaming engine.

Runs entirely on a remote cloud server. You upload a video file + a YouTube
stream key through the web dashboard; this server encodes the video in an
infinite loop and pushes it to YouTube RTMP via FFmpeg.
"""
import os
import re
import json
import shutil
import signal
import asyncio
import subprocess
import tempfile
from pathlib import Path
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException, Request, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
from pydantic import BaseModel

# --------------------------------------------------------------------------- #
# Paths / constants
# --------------------------------------------------------------------------- #
BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
STATIC_DIR = BASE_DIR / "static"
LOG_DIR = BASE_DIR / "logs"
UPLOAD_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

MAX_UPLOAD_BYTES = 8 * 1024 * 1024 * 1024  # 8 GB guard for a single file
ALLOWED_EXT = {".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".ts", ".flv",
               ".wmv", ".mp3", ".wav", ".flac", ".m4a", ".aac", ".ogg",
               ".jpg", ".jpeg", ".png", ".webp"}

APP = FastAPI(title="StreamZop-lite", version="1.0.0")
APP.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

# --------------------------------------------------------------------------- #
# In-memory runtime state
# --------------------------------------------------------------------------- #
class StreamState:
    def __init__(self):
        self.process: Optional[asyncio.subprocess.Process] = None
        self.running = False
        self.started_at: Optional[datetime] = None
        self.media_file: Optional[str] = None
        self.title: Optional[str] = None
        self.res: str = "720p"
        self.fps: int = 30
        self.error: Optional[str] = None
        self.last_frame: Optional[str] = None   # last "frame=" value seen
        self._reader_task: Optional[asyncio.Task] = None
        self._log_tail: list = []
        self._log_cap = 400

    def push_log(self, line: str):
        self._log_tail.append(line)
        if len(self._log_tail) > self._log_cap:
            self._log_tail = self._log_tail[-self._log_cap:]

state = StreamState()

# --------------------------------------------------------------------------- #
# Schemas
# --------------------------------------------------------------------------- #
class StartRequest(BaseModel):
    stream_key: str
    resolution: str = "720p"     # 720p | 1080p
    fps: int = 30                # 30 | 60
    bitrate: int = 0             # 0 = auto per resolution
    title: str = "StreamZop loop"
<<<<<<< HEAD
    loop: bool = True            # loop video infinitely (no gap on end)
=======
>>>>>>> 97f8da96bbba4e0566808717ed490436abaa16f2


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def ffprobe(path: str) -> dict:
    """Return basic media info via ffprobe."""
    cmd = [
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", path,
    ]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return json.loads(out.stdout or "{}")
    except Exception as e:
        return {"error": str(e)}


def resolution_geometry(res: str) -> tuple:
    return {"720p": (1280, 720), "1080p": (1920, 1080)}.get(res, (1280, 720))


def default_bitrate(res: str, fps: int) -> int:
    base = 4500000 if res == "1080p" else 2500000
    if fps >= 60:
        base = int(base * 1.5)
    return base


async def read_frame_line(line: str):
    m = re.search(r"frame=(\d+)", line)
    if m:
        state.last_frame = m.group(1)


async def log_treader(stream):
    while True:
        line = await stream.readline()
        if not line:
            break
        text = line.decode(errors="replace").rstrip("\n")
        if text:
            state.push_log(text)
            await read_frame_line(text)


# --------------------------------------------------------------------------- #
# FFmpeg command builder
# --------------------------------------------------------------------------- #
def build_ffmpeg_cmd(media: str, key: str, res: str, fps: int,
<<<<<<< HEAD
                     bitrate: int, out_rtmp: str, loop: bool = True) -> list:
    w, h = resolution_geometry(res)
    br = bitrate or default_bitrate(res, fps)
    # input options: -re reads at real-time pace; -stream_loop -1 loops forever
    inp_opts = ["-re"]
    if loop:
        inp_opts += ["-stream_loop", "-1"]
    inp_opts += ["-i", media]
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "info",
        *inp_opts,
=======
                     bitrate: int, out_rtmp: str) -> list:
    w, h = resolution_geometry(res)
    br = bitrate or default_bitrate(res, fps)
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "info",
        # loop the input forever, read at real-time pace
        "-re", "-stream_loop", "-1", "-i", media,
>>>>>>> 97f8da96bbba4e0566808717ed490436abaa16f2
        # video
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-tune", "zerolatency",
        "-profile:v", "high",
        "-pix_fmt", "yuv420p",
        "-r", str(fps),
        "-g", str(fps * 2),
        "-keyint_min", str(fps * 2),
        "-sc_threshold", "0",
        "-b:v", f"{br}",
        "-maxrate", f"{int(br * 1.2)}",
        "-bufsize", f"{int(br * 1.5)}",
        "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,"
               f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1",
        # audio (guarantee an AAC track exists for YouTube)
        "-c:a", "aac",
        "-ar", "44100",
        "-ac", "2",
        "-b:a", "192k",
        # output format
        "-f", "flv",
        "-flvflags", "no_duration_filesize",
        "-reconnect", "1",
        "-reconnect_streamed", "1",
        "-reconnect_delay_max", "5",
        out_rtmp,
    ]
    return cmd


# --------------------------------------------------------------------------- #
# API: status
# --------------------------------------------------------------------------- #
def _status_payload() -> dict:
    return {
        "running": state.running,
        "started_at": state.started_at.isoformat() if state.started_at else None,
        "media_file": state.media_file,
        "title": state.title,
        "resolution": state.res,
        "fps": state.fps,
        "error": state.error,
        "last_frame": state.last_frame,
        "elapsed_sec": int((datetime.now() - state.started_at).total_seconds())
        if state.running and state.started_at else 0,
        "log_tail": state._log_tail[-120:],
    }


@APP.get("/api/status")
async def get_status():
    return JSONResponse(_status_payload())


# --------------------------------------------------------------------------- #
# API: media
# --------------------------------------------------------------------------- #
@APP.get("/api/media")
async def list_media():
    files = []
    for p in sorted(UPLOAD_DIR.iterdir()):
        if p.is_file() and p.suffix.lower() in ALLOWED_EXT:
            files.append({
                "name": p.name,
                "size_mb": round(p.stat().st_size / (1024 * 1024), 2),
                "modified": datetime.fromtimestamp(p.stat().st_mtime).isoformat(),
            })
    return JSONResponse({"files": files, "selected": state.media_file})


@APP.post("/api/upload")
async def upload(file: UploadFile = File(...)):
    suffix = Path(file.filename or "upload.mp4").suffix.lower()
    if suffix not in ALLOWED_EXT:
        raise HTTPException(400, f"Unsupported file type: {suffix}")
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", file.filename or "upload.mp4")
    dest = UPLOAD_DIR / safe_name
    received = 0
    with open(dest, "wb") as out:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            received += len(chunk)
            if received > MAX_UPLOAD_BYTES:
                out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(413, "File too large")
            out.write(chunk)
    info = ffprobe(str(dest))
    dur = None
    if info.get("format", {}).get("duration"):
        try:
            dur = round(float(info["format"]["duration"]), 1)
        except Exception:
            dur = None
    return JSONResponse({
        "name": safe_name, "size_mb": round(received / (1024 * 1024), 2),
        "duration_sec": dur, "ok": True,
    })


# ---- chunked upload (works through Cloudflare tunnel body limits) ---- #
@APP.post("/api/upload_chunk")
async def upload_chunk(request: Request, name: str = Query(...), offset: int = 0):
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", name or "upload.mp4")
    if Path(safe).suffix.lower() not in ALLOWED_EXT:
        raise HTTPException(400, f"Unsupported file type: {Path(safe).suffix}")
    part = UPLOAD_DIR / (safe + ".part")
    data = await request.body()
    if offset + len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File too large")
    with open(part, "ab" if offset > 0 else "wb") as f:
        f.write(data)
    return JSONResponse({"ok": True, "received": offset + len(data)})


@APP.post("/api/upload_finalize")
async def upload_finalize(payload: dict):
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", payload.get("name") or "upload.mp4")
    part = UPLOAD_DIR / (safe + ".part")
    if not part.exists():
        raise HTTPException(400, "No partial upload found for this name")
    dest = UPLOAD_DIR / safe
    part.replace(dest)
    info = ffprobe(str(dest))
    dur = None
    if info.get("format", {}).get("duration"):
        try:
            dur = round(float(info["format"]["duration"]), 1)
        except Exception:
            dur = None
    return JSONResponse({
        "ok": True, "name": safe,
        "size_mb": round(dest.stat().st_size / (1024 * 1024), 2),
        "duration_sec": dur,
    })


# ---- fetch media from a Google Drive share link or any direct URL ---- #
@APP.post("/api/fetch_media")
async def fetch_media(payload: dict):
    url = (payload.get("url") or "").strip()
    if not url:
        raise HTTPException(400, "Paste a Google Drive link or a direct file URL")

    # Google Drive share link -> download server-side with gdown
    m = (re.search(r"/file/d/([A-Za-z0-9_-]{10,})", url)
         or re.search(r"[?&]id=([A-Za-z0-9_-]{10,})", url)
         or re.search(r"/folders/([A-Za-z0-9_-]{10,})", url))
    if m and ("drive.google" in url or "docs.google" in url):
        fid = m.group(1)
        try:
            import gdown
        except ImportError:
            raise HTTPException(500, "gdown not installed on server (pip install gdown)")
        is_folder = "/folders/" in url
        before = {p.name for p in UPLOAD_DIR.iterdir()}
        try:
            if is_folder:
                gdown.download_folder(id=fid, output=str(UPLOAD_DIR), quiet=True, use_cookies=False)
            else:
                gdown.download(id=fid, output=str(UPLOAD_DIR), quiet=True, use_cookies=False)
        except Exception as e:
            raise HTTPException(502, f"Drive download failed: {e}. "
                                     "Make sure sharing is set to 'Anyone with the link'.")
        new = [p for p in UPLOAD_DIR.iterdir()
               if p.is_file() and p.name not in before
               and p.suffix.lower() in ALLOWED_EXT and not p.name.endswith(".part")]
        if not new:
            raise HTTPException(502, "Drive returned no downloadable media file. "
                                     "Check the link and sharing permissions.")
        dest = max(new, key=lambda p: p.stat().st_size)
        return JSONResponse({"ok": True, "name": dest.name,
                             "size_mb": round(dest.stat().st_size / (1024 * 1024), 2),
                             "source": "google_drive"})

    # plain http(s) direct file URL
    if not re.match(r"^https?://", url):
        raise HTTPException(400, "Not a Google Drive link or an http(s) URL")
    name = payload.get("name") or url.split("?")[0].rstrip("/").split("/")[-1] or "download.mp4"
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    if Path(safe).suffix.lower() not in ALLOWED_EXT:
        safe += ".mp4"
    dest = UPLOAD_DIR / safe
    try:
<<<<<<< HEAD
        received = 0
        # try aria2c first (multi-connection, fastest), then curl, then python fallback
        for dl_cmd in (
            ["aria2c", "-x", "16", "-s", "16", "-k", "1M", "-o", safe, "-d", str(UPLOAD_DIR), url],
            ["curl", "-L", "--retry", "3", "--retry-delay", "2", "-o", str(dest), url],
        ):
            try:
                state.push_log(f"[Download] Trying: {' '.join(dl_cmd[:2])}…")
                proc = await asyncio.create_subprocess_exec(
                    *dl_cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.STDOUT,
                )
                while True:
                    line = await proc.stdout.readline()
                    if not line:
                        break
                    state.push_log(line.decode(errors="replace").rstrip())
                await proc.wait()
                if proc.returncode == 0 and dest.exists() and dest.stat().st_size > 0:
                    received = dest.stat().st_size
                    state.push_log(f"[Download] Completed: {received / (1024*1024):.1f} MB")
                    break
            except FileNotFoundError:
                continue
            except Exception as e:
                state.push_log(f"[Download] {dl_cmd[0]} failed: {e}")
        else:
            # python fallback (single-threaded)
            state.push_log("[Download] Falling back to Python downloader…")
            import urllib.request as _ur
            req = _ur.Request(url, headers={"User-Agent": "Mozilla/5.0 StreamZop/1.0"})
            with _ur.urlopen(req, timeout=120) as resp, open(dest, "wb") as f:
                while True:
                    chunk = resp.read(1024 * 1024)
                    if not chunk:
                        break
                    received += len(chunk)
                    if received > MAX_UPLOAD_BYTES:
                        raise HTTPException(413, "File too large")
                    f.write(chunk)
        if received == 0 or not dest.exists():
            dest.unlink(missing_ok=True)
            raise HTTPException(502, "URL download failed (all methods)")
    except HTTPException:
        raise
    except Exception as e:
        dest.unlink(missing_ok=True)
=======
        import urllib.request as _ur
        req = _ur.Request(url, headers={"User-Agent": "Mozilla/5.0 StreamZop/1.0"})
        received = 0
        with _ur.urlopen(req, timeout=120) as resp, open(dest, "wb") as f:
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                received += len(chunk)
                if received > MAX_UPLOAD_BYTES:
                    raise HTTPException(413, "File too large")
                f.write(chunk)
        if received == 0:
            dest.unlink(missing_ok=True)
            raise HTTPException(502, "URL returned an empty response")
    except HTTPException:
        raise
    except Exception as e:
>>>>>>> 97f8da96bbba4e0566808717ed490436abaa16f2
        raise HTTPException(502, f"URL download failed: {e}")
    return JSONResponse({"ok": True, "name": safe,
                         "size_mb": round(received / (1024 * 1024), 2),
                         "source": "url"})


# ---- scan the server's disk (e.g. files added via the Colab file panel) ---- #
@APP.post("/api/scan")
async def scan_server():
    roots = [Path("/content"), BASE_DIR, Path.home()]
    skip_names = {"uploads", "logs", ".git", "static", "__pycache__", ".cache",
                  "sample_data", ".config", "drive", "site-packages"}
    found, imported = [], []
    for root in roots:
        if not root.exists():
            continue
        try:
            it = root.rglob("*")
            for p in it:
                if len(found) >= 80:
                    break
                try:
                    if not p.is_file() or p.suffix.lower() not in ALLOWED_EXT:
                        continue
                    if any(part in skip_names for part in p.parts):
                        continue
                    if p.stat().st_size < 1024:
                        continue
                    rel = str(p)
                    if rel in found:
                        continue
                    found.append(rel)
                    dest = UPLOAD_DIR / p.name
                    if not dest.exists():
                        try:
                            os.link(p, dest)
                        except OSError:
                            shutil.copy2(p, dest)
                        imported.append(p.name)
                except OSError:
                    continue
        except OSError:
            continue
    return JSONResponse({"ok": True, "found": found, "imported": imported})


@APP.post("/api/select_media")
async def select_media(payload: dict):
    name = payload.get("name")
    p = UPLOAD_DIR / Path(name or "").name
    if not p.exists():
        raise HTTPException(404, "File not found on server")
    state.media_file = str(p)
    return JSONResponse({"selected": state.media_file})


@APP.delete("/api/media")
async def delete_media(payload: dict):
    name = payload.get("name")
    p = UPLOAD_DIR / Path(name or "").name
    if p.exists():
        p.unlink()
    if state.media_file == str(p):
        state.media_file = None
    return JSONResponse({"ok": True})


# --------------------------------------------------------------------------- #
# API: stream control
# --------------------------------------------------------------------------- #
@APP.post("/api/start")
async def start_stream(req: StartRequest):
    if state.running:
        raise HTTPException(409, "A stream is already running")
    media = state.media_file
    if not media or not Path(media).exists():
        raise HTTPException(400, "No media selected. Upload and select a file first.")

    key = req.stream_key.strip()
    if not key:
        raise HTTPException(400, "Missing YouTube stream key")

    res = req.resolution if req.resolution in ("720p", "1080p") else "720p"
    fps = 60 if int(req.fps) == 60 else 30
    out_rtmp = f"rtmp://a.rtmp.youtube.com/live2/{key}"

<<<<<<< HEAD
    cmd = build_ffmpeg_cmd(media, key, res, fps, req.bitrate, out_rtmp, req.loop)
=======
    cmd = build_ffmpeg_cmd(media, key, res, fps, req.bitrate, out_rtmp)
>>>>>>> 97f8da96bbba4e0566808717ed490436abaa16f2

    state.running = True
    state.error = None
    state.started_at = datetime.now()
    state.media_file = media
    state.title = req.title
    state.res = res
    state.fps = fps
    state.last_frame = None
    state._log_tail = []
    state.push_log(" ".join(c if len(c) < 40 else c for c in cmd))

<<<<<<< HEAD
    # auto-restart wrapper task
    async def ffmpeg_runner():
        while state.running:
            try:
                proc = await asyncio.create_subprocess_exec(
                    *cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.STDOUT,
                )
                state.process = proc
                state.push_log(f"[FFmpeg started, PID {proc.pid}]")
                state._reader_task = asyncio.create_task(log_treader(proc.stdout))
                await proc.wait()
                if not state.running:
                    state.push_log("[FFmpeg stopped by user]")
                    break
                # ffmpeg exited unexpectedly — auto-restart after short delay
                state.push_log(f"[FFmpeg exited code {proc.returncode}, restarting in 5s…]")
                await asyncio.sleep(5)
            except Exception as e:
                if not state.running:
                    break
                state.push_log(f"[FFmpeg runner error: {e}, restarting in 5s…]")
                await asyncio.sleep(5)

    state._reader_task = asyncio.create_task(ffmpeg_runner())

    # give ffmpeg a moment to either connect or crash
    await asyncio.sleep(4)
    # check if the runner task has already failed (unlikely after 4s)
    if state._reader_task.done():
        state.running = False
        state.error = "FFmpeg failed to start (check logs)"
=======
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        state.process = proc
        state._reader_task = asyncio.create_task(log_treader(proc.stdout))
    except Exception as e:
        state.running = False
        state.error = f"Failed to start FFmpeg: {e}"
        raise HTTPException(500, str(e))

    # give ffmpeg a moment to either connect or crash
    await asyncio.sleep(4)
    if proc.returncode is not None:
        state.running = False
        state.error = f"FFmpeg exited immediately (code {proc.returncode}). Check stream key & logs."
>>>>>>> 97f8da96bbba4e0566808717ed490436abaa16f2
        return JSONResponse({"started": False, "error": state.error,
                             "log_tail": state._log_tail[-60:]}, status_code=502)

    return JSONResponse({"started": True, "log_tail": state._log_tail[-40:]})


@APP.post("/api/stop")
async def stop_stream():
<<<<<<< HEAD
    state.running = False
    # cancel the runner task
    if state._reader_task and not state._reader_task.done():
        state._reader_task.cancel()
        try:
            await state._reader_task
        except asyncio.CancelledError:
            pass
    proc = state.process
    if proc and proc.returncode is None:
        try:
            proc.terminate()
            await asyncio.wait_for(proc.wait(), timeout=8)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
=======
    proc = state.process
    if not proc or proc.returncode is not None:
        state.running = False
        return JSONResponse({"stopped": True, "already": True})
    try:
        proc.terminate()
        await asyncio.wait_for(proc.wait(), timeout=8)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass
    state.running = False
>>>>>>> 97f8da96bbba4e0566808717ed490436abaa16f2
    state.push_log("Stream stopped by user.")
    return JSONResponse({"stopped": True})


# --------------------------------------------------------------------------- #
# Static dashboard
# --------------------------------------------------------------------------- #
@APP.get("/", response_class=HTMLResponse)
async def index():
    return FileResponse(STATIC_DIR / "index.html")


@APP.get("/healthz")
async def health():
    return JSONResponse({"ok": True, "ffmpeg": shutil.which("ffmpeg") is not None,
                         "running": state.running})


# Serve static assets (css/js if split later)
if STATIC_DIR.exists():
    APP.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# --------------------------------------------------------------------------- #
<<<<<<< HEAD
# Colab keepalive / anti-idle
# --------------------------------------------------------------------------- #
import threading
import time as _time

_keepalive_thread = None
_keepalive_stop = threading.Event()


def _keepalive_loop():
    """Ping a local endpoint every 30s to keep Colab VM alive."""
    import urllib.request
    while not _keepalive_stop.is_set():
        try:
            urllib.request.urlopen("http://127.0.0.1:7860/healthz", timeout=5)
        except Exception:
            pass
        _keepalive_stop.wait(30)


def start_keepalive():
    global _keepalive_thread
    if _keepalive_thread is None or not _keepalive_thread.is_alive():
        _keepalive_stop.clear()
        _keepalive_thread = threading.Thread(target=_keepalive_loop, daemon=True)
        _keepalive_thread.start()


def stop_keepalive():
    _keepalive_stop.set()
    if _keepalive_thread:
        _keepalive_thread.join(timeout=5)


# --------------------------------------------------------------------------- #
=======
>>>>>>> 97f8da96bbba4e0566808717ed490436abaa16f2
# Run
# --------------------------------------------------------------------------- #
if __name__ == "__main__":
    import uvicorn
<<<<<<< HEAD
    start_keepalive()
    try:
        uvicorn.run(APP, host="0.0.0.0", port=int(os.environ.get("PORT", "7860")))
    finally:
        stop_keepalive()
=======
    uvicorn.run(APP, host="0.0.0.0", port=int(os.environ.get("PORT", "7860")))
>>>>>>> 97f8da96bbba4e0566808717ed490436abaa16f2
