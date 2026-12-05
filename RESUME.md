# StreamZop — UPDATED (2026-12-05)

All work finished and verified. Nothing pending.

- All updated files pushed to https://github.com/sanskarsaste-code/Streemzop (branch master)
  and SHA1-verified against the GitHub API: app.py, static/index.html, requirements.txt,
  colab_streamzop.ipynb, README.md, .dockerignore, Dockerfile — all MATCH.
- colab_streamzop.ipynb: JSON valid, 6 cells, REPO_URL pre-filled
  ("https://github.com/sanskarsaste-code/Streemzop.git") — user never edits it.

## New Features (this update)
- **Loop video toggle** in dashboard (Step 2 → checked by default): when ON, video restarts
  seamlessly with zero gap when it ends; when OFF, stream stops at video end.
- **Auto-restart on ffmpeg crash**: if the encoder exits unexpectedly, it restarts
  automatically within 5 seconds — stream continues without manual intervention.
- **Faster large-file downloads** (4–5 GB): direct URL fetch now uses `aria2c` (16 connections)
  or `curl` with retry; falls back to Python. Google Drive fetch unchanged (gdown).
- **UI guidance**: prominent hint to use Drive fetch or direct URL for 2–3 hour videos.

## Existing Features
- 8 MB chunked uploads (fixes tunnel "Upload failed (network error)")
- Google Drive/URL server-side fetch (/api/fetch_media via gdown), /api/scan import
- Local TestClient tests green (healthz, chunk round-trip, fetch error paths, scan, status)

## How the user launches
1. Open https://colab.research.google.com/github/sanskarsaste-code/Streemzop/blob/main/colab_streamzop.ipynb
2. Runtime → Run all (no editing).
3. Open the printed https://xxxx.trycloudflare.com URL.
4. Add video: drag-drop (chunked) OR paste Google Drive "Anyone with the link" link (best for big files)
   OR paste any direct video URL (fastest via aria2c/curl).
5. Paste YouTube stream key → choose quality/FPS → **Loop video** checkbox → START STREAM.
   Keep Colab tab open; new URL each session.

## Notes
- GitHub browser login may ask device verification (GitHub Mobile push); retry login — it passed on 2nd attempt.
- Keep dashboard URL + stream key private. Never push uploads/.
