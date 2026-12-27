# AI Video Studio

Exact hybrid architecture combining **Next.js frontend**, **FastAPI modular pipelines**, **ComfyUI Wan 2.2 / LTX-2.5 workflows**, **free-tier round-robin video/image/audio rotation**, and **FFmpeg auto-editing**.

```text
ai-video-studio/
├── frontend/                 # Next.js (App Router + Tailwind CSS)
│   ├── app/
│   └── components/
├── backend/
│   ├── main.py               # FastAPI orchestrator
│   ├── pipelines/
│   │   ├── script.py         # Auto script expand + Character DNA + 9-engine prompts
│   │   ├── image_gen.py      # Cloudflare FLUX + Leonardo + Pollinations
│   │   ├── video_gen.py      # Round-robin free queue + ComfyUI Wan 2.2 / LTX-2.5
│   │   ├── audio_gen.py      # Edge-TTS + ElevenLabs + Stable Audio / Suno / local music
│   │   ├── editor.py         # FFmpeg Ken Burns, stitch, SRT burn-in, color grade, upscale
│   │   ├── studio_render.py  # Real local MP4 shot renderer & Scenebuilder stitcher
│   │   └── reel_downloader.py # Safe public IG/YT/FB yt-dlp Reel & MP3 downloader
│   └── comfyui_workflows/
│       ├── wan22_i2v_t2v.json
│       └── ltx25_audio_multishot.json
├── models/                   # Downloaded local weights (Wan 2.2, LTX-2.5, FLUX)
├── docker-compose.yml
└── README.md
```

## Quick Start (Local)

### 1. Backend (FastAPI)
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
API Docs: `http://localhost:8000/docs`

### 2. Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev
```
Open: `http://localhost:3000`

### 3. Docker Compose (All-in-One)
```bash
cp .env.example .env
docker compose up
```

## Free-First Unlimited Strategy

- **Hosted Free Rotation:** Veo 3.1/Flow (50/day), Dreamina Seedance 2.0/2.5 (120/day), Kling, Hailuo, Runway (125 one-time), fal.ai MiniMax H3, Cloudflare Workers AI FLUX (10,000 Neurons/day ~200 images), Stable Audio (50/mo commercial), Edge-TTS (unlimited).
- **Truly Unlimited Local / Cheap GPU:** Point `COMFYUI_URL` to local ComfyUI or RunPod/Vast.ai running **Wan 2.2 (Apache 2.0)** or **LTX-2.5 (audio + multi-shot)** using the templates in `backend/comfyui_workflows/`.
- **Clean Zero-Watermark Output:** Local renders and FFmpeg stitching stay watermark-free without bypassing third-party marks.
