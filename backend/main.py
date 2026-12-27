"""
AI Video Studio — FastAPI Backend Orchestrator.
Ties together:
  - pipelines/script.py     (auto-expand prompt -> shots + DNA + 9-engine prompts)
  - pipelines/image_gen.py  (Cloudflare FLUX / Leonardo / Pollinations / ComfyUI)
  - pipelines/video_gen.py  (Round-Robin free queue + Wan 2.2 / LTX-2.5 local ComfyUI)
  - pipelines/audio_gen.py  (Edge-TTS / ElevenLabs / Stable Audio / Suno / local music)
  - pipelines/editor.py     (FFmpeg Ken Burns, stitch, SRT captions, color grade, upscale)
"""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from pipelines.audio_gen import AUDIO_PROVIDERS, synthesize_dialogue
from pipelines.editor import generate_srt, has_ffmpeg, image_to_clip_cmd, stitch_movie_cmd
from pipelines.image_gen import IMAGE_PROVIDERS, generate_shot_image
from pipelines.script import STYLE_PRESETS, expand_script, expand_with_groq_optional
from pipelines.video_gen import VideoQueueRotator, dispatch_comfyui_video

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
WORKFLOW_DIR = Path(__file__).resolve().parent / "comfyui_workflows"
DATA_DIR.mkdir(parents=True, exist_ok=True)
PROJECTS_FILE = DATA_DIR / "projects.json"

app = FastAPI(title="AI Video Studio API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

rotator = VideoQueueRotator()


def _load_projects() -> List[Dict]:
    if PROJECTS_FILE.exists():
        try:
            d = json.loads(PROJECTS_FILE.read_text(encoding="utf-8"))
            if isinstance(d, list):
                return d
        except (json.JSONDecodeError, OSError):
            pass
    return []


def _save_projects(items: List[Dict]) -> None:
    PROJECTS_FILE.write_text(json.dumps(items[:100], indent=2, ensure_ascii=False), encoding="utf-8")


class ScriptRequest(BaseModel):
    topic: str = Field(..., min_length=2, max_length=300)
    style: str = "action_fight"
    lang: str = "hinglish"
    platform: str = "Instagram Reels"
    mood: str = "epic"
    aspect: str = "9:16"
    scene_count: int = Field(6, ge=2, le=120)
    use_groq: bool = False


class QueueBatchRequest(BaseModel):
    project_id: str
    prefer_local: bool = False
    require_audio: bool = False
    scenes: List[Dict]


class ImageRequest(BaseModel):
    prompt: str
    width: int = 720
    height: int = 1280
    seed: Optional[int] = None


class AudioRequest(BaseModel):
    text: str
    voice: str = "hi-IN-MadhurNeural"
    filename: str = "voice.mp3"


class ComfyDispatchRequest(BaseModel):
    workflow: str = "wan22_i2v_t2v.json"  # or "ltx25_audio_multishot.json"
    prompt: str
    width: int = 720
    height: int = 1280
    seed: Optional[int] = None


class EditPlanRequest(BaseModel):
    aspect: str = "9:16"
    resolution: str = "1080p"
    grade: str = "teal_orange"
    bgm_path: str = ""
    scenes: List[Dict]


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "ffmpeg_installed": has_ffmpeg(),
        "styles": STYLE_PRESETS,
        "workflows": [p.name for p in WORKFLOW_DIR.glob("*.json")],
        "comfyui_url": os.getenv("COMFYUI_URL", "http://127.0.0.1:8188"),
    }


@app.get("/api/providers")
def list_all_providers():
    return {
        "video": rotator.status(),
        "image": IMAGE_PROVIDERS,
        "audio": AUDIO_PROVIDERS,
    }


@app.post("/api/providers/reset-daily")
def reset_daily():
    rotator.reset_daily()
    return {"ok": True, "video": rotator.status()}


@app.post("/api/pipelines/script")
async def pipeline_script(req: ScriptRequest):
    hook = await expand_with_groq_optional(req.topic, req.style, req.lang, req.scene_count) if req.use_groq else None
    project = expand_script(
        topic=req.topic,
        style=req.style,
        lang=req.lang,
        platform=req.platform,
        mood=req.mood,
        aspect=req.aspect,
        scene_count=req.scene_count,
        custom_hook=hook,
    )
    items = _load_projects()
    items.insert(0, project)
    _save_projects(items)
    return project


@app.post("/api/pipelines/image")
async def pipeline_image(req: ImageRequest):
    out_file = DATA_DIR / "images" / f"{uuid.uuid4().hex[:8]}.png"
    return await generate_shot_image(req.prompt, out_file, req.width, req.height, req.seed)


@app.post("/api/pipelines/video/queue")
def pipeline_video_queue(req: QueueBatchRequest):
    jobs = []
    for i, sc in enumerate(req.scenes, start=1):
        prov = rotator.pick_next(prefer_local=req.prefer_local, require_audio=req.require_audio)
        jobs.append({
            "job_id": f"job_{uuid.uuid4().hex[:8]}",
            "project_id": req.project_id,
            "shot": i,
            "title": sc.get("title", f"SHOT {i}"),
            "provider_id": prov.id,
            "provider_name": prov.name,
            "tier": prov.tier,
            "native_audio": prov.native_audio,
            "status": "ready_local" if prov.reset_period == "unlimited" else "queued_free_credit",
        })
    return {"ok": True, "jobs": jobs, "video_providers": rotator.status()}


@app.post("/api/pipelines/video/comfyui")
async def pipeline_comfyui(req: ComfyDispatchRequest):
    wf_path = WORKFLOW_DIR / Path(req.workflow).name
    if not wf_path.exists():
        raise HTTPException(status_code=404, detail=f"Workflow not found: {req.workflow}")
    return await dispatch_comfyui_video(wf_path, req.prompt, req.width, req.height, req.seed)


@app.post("/api/pipelines/audio")
async def pipeline_audio(req: AudioRequest):
    out_file = DATA_DIR / "audio" / Path(req.filename).name
    return await synthesize_dialogue(req.text, out_file, voice=req.voice)


@app.post("/api/pipelines/editor/plan")
def pipeline_editor_plan(req: EditPlanRequest):
    clips = [
        " ".join(
            image_to_clip_cmd(
                image_path=f"scene_{i+1:02d}.png",
                output_path=f"clip_{i+1:02d}.mp4",
                duration=float(sc.get("duration", 5)),
                aspect=req.aspect,
                resolution=req.resolution,
                camera=sc.get("camera", "zoom-in"),
                grade=req.grade,
            )
        )
        for i, sc in enumerate(req.scenes)
    ]
    stitch = " ".join(
        stitch_movie_cmd(
            concat_file="clips.txt",
            output_path="final_movie.mp4",
            aspect=req.aspect,
            resolution=req.resolution,
            grade=req.grade,
            srt_path="captions.srt",
            bgm_path=req.bgm_path,
        )
    )
    return {
        "ffmpeg_installed": has_ffmpeg(),
        "srt": generate_srt(req.scenes),
        "clip_commands": clips,
        "stitch_command": stitch,
    }


@app.get("/api/projects")
def get_projects():
    return {"projects": _load_projects()}


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: str):
    items = _load_projects()
    kept = [p for p in items if p.get("id") != project_id]
    _save_projects(kept)
    return {"ok": True, "removed": len(items) - len(kept)}
