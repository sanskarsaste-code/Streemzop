---
title: StreamZop - Free 24/7 Continuous Loop Streaming
emoji: 🎥
colorFrom: green
colorTo: black
sdk: docker
app_port: 7860
pinned: false
license: mit
---

# StreamZop — Free 24/7 Cloud Loop Streamer for YouTube

StreamZop is a web-based 24/7 live streaming application designed to loop video files continuously to YouTube (or Twitch / Kick / Facebook) via RTMP stream keys.

It runs **100% on cloud remote servers**, meaning **your local PC/computer does NOT need to process video or stay powered on.**

---

## Features

- 🎥 **Continuous Video Looping**: Upload any MP4, MKV, MOV, or WEBM video and loop it infinitely.
- 📂 **Google Drive / URL Fetch**: Paste a Drive share link or direct URL and the server downloads it itself (tunnel-safe, best for big files).
- 🧩 **Chunked Uploads**: Files are sent in 8 MB chunks, so uploads work even through free Cloudflare quick tunnels.
- ☁️ **100% Cloud Server-Side Encoding**: Zero CPU/GPU usage on your local device.
- 🔑 **YouTube RTMP Integration**: Enter your YouTube Live Stream Key and hit **Start**.
- ⚙️ **Quality Control**: Select 720p 30fps or 1080p 30/60fps streaming presets.
- 📊 **Real-time Monitoring**: Monitor FFmpeg encoder logs, live status, frame count, and uptime directly in the UI.
- 🎨 **StreamZop Dark Theme**: Sleek UI modelled after live streaming SaaS platforms.

---

## Free Deployment Options

> ⚠️ **Update:** Hugging Face now requires a paid PRO plan for Docker/Gradio Spaces,
> so use one of the free options below instead.

### Option A — Google Colab (100% free, no credit card, fits 4–5 hrs/day) ✅ Recommended
1. Open `colab_streamzop.ipynb` from the GitHub repo in [colab.research.google.com](https://colab.research.google.com)
   (`REPO_URL` is already set to this repo — no editing needed).
2. Run all cells → a public `https://....trycloudflare.com` URL is printed.
3. Open that URL anywhere → add a video (upload, Google Drive link, or server scan) → paste stream key → **START STREAM**.

> Tip: large videos (over ~100 MB) are best added via the **Google Drive** option —
> the Colab server downloads them directly from Drive and the free tunnel never has to carry them.

The stream runs on Google's cloud servers while the Colab tab stays open
(typically 4–12 hours per free session — matches a 4–5 hrs/day schedule).

### Option B — Oracle Cloud "Always Free" VPS (true 24/7, free forever)
1. Sign up at [oracle.com/cloud/free](https://www.oracle.com/cloud/free/) (card needed only for identity check, ₹0 charged).
2. Create an **A1 Flex** instance (up to 4 OCPU / 24 GB RAM — Always Free).
3. Install Docker, then: `docker build -t streamzop . && docker run -d -p 7860:7860 -v /data/uploads:/app/uploads streamzop`
4. Open `http://<server-ip>:7860` in your browser — streams 24/7.

### Option C — Hugging Face Space (if you have PRO)
The included `Dockerfile` + `README.md` metadata work as before: create a Space with the **Docker** SDK and upload the project files.

---

## YouTube Studio Setup
1. Go to [YouTube Studio](https://studio.youtube.com).
2. Click **Go Live** top right.
3. Under **Stream settings**, copy your **Stream Key** (`rtmp://...`).
4. Paste it into your StreamZop dashboard and click **Start Stream**.
5. Within 30–60 seconds, YouTube will detect the incoming cloud stream and turn your stream **LIVE**!

---

## Local Development (Optional)
If you wish to test locally before deploying:

```bash
pip install -r requirements.txt
python app.py
```
Open `http://localhost:7860` in your browser.
