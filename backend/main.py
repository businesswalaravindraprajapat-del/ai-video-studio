"""
AI Video Studio — FastAPI Backend Orchestrator (Google Flow x Kling AI Engine).
"""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from pipelines.audio_gen import AUDIO_PROVIDERS, synthesize_dialogue
from pipelines.editor import generate_srt, has_ffmpeg, image_to_clip_cmd, stitch_movie_cmd
from pipelines.image_gen import IMAGE_PROVIDERS, generate_shot_image
from pipelines.reel_downloader import build_ytdlp_command, download_public_reel, has_ytdlp, validate_reel_url
from pipelines.script import STYLE_PRESETS, expand_script, expand_with_groq_optional
from pipelines.studio_render import render_single_shot, save_data_url, stitch_shots_to_movie
from pipelines.video_gen import VideoQueueRotator, dispatch_comfyui_video

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
WORKFLOW_DIR = Path(__file__).resolve().parent / "comfyui_workflows"
for sub in ("renders", "uploads", "thumbs", "work"):
    (DATA_DIR / sub).mkdir(parents=True, exist_ok=True)

PROJECTS_FILE = DATA_DIR / "projects.json"
ASSETS_FILE = DATA_DIR / "assets.json"
ELEMENTS_FILE = DATA_DIR / "elements.json"

ALLOWED_BUCKETS = {"renders", "uploads", "thumbs"}

app = FastAPI(title="FlowForge / AI Video Studio API", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

rotator = VideoQueueRotator()


def _read_json(path: Path, default):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            pass
    return default


def _write_json(path: Path, data) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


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
    workflow: str = "wan22_i2v_t2v.json"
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


class GenerateShotRequest(BaseModel):
    prompt: str = Field(..., min_length=2, max_length=1500)
    mode: str = "text_to_video"  # text_to_video | frames_to_video | ingredients_to_video | extend
    model: str = "local_studio_mp4"
    style: str = "action_fight"
    aspect: str = "9:16"
    camera: str = "zoom-in"
    grade: str = "teal_orange"
    duration: float = Field(5.0, ge=2.0, le=30.0)
    dialogue: str = ""
    voice: str = "hi-IN-SwaraNeural"
    speaker_name: str = "Narrator"
    frame_filename: Optional[str] = None
    frame_data_url: Optional[str] = None
    use_audio_bed: bool = True
    burn_captions: bool = True
    seed: Optional[int] = None


class UploadFrameRequest(BaseModel):
    filename: str = "frame.png"
    data_url: str


class ElementRequest(BaseModel):
    name: str
    role: str = "Character"
    dna: str
    voice: str = "hi-IN-MadhurNeural"
    color: str = "#f59e0b"
    image_filename: Optional[str] = None


class StitchRequest(BaseModel):
    filenames: List[str]
    aspect: str = "9:16"
    title: str = "FlowForge Stitched Movie"


class DownloadReelRequest(BaseModel):
    url: str = Field(..., min_length=8, max_length=500)
    quality: str = "1080p"  # best_mp4 | 1080p | 720p | audio_mp3


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "version": "2.1.0",
        "ffmpeg_installed": has_ffmpeg(),
        "ytdlp_installed": has_ytdlp(),
        "styles": STYLE_PRESETS,
        "workflows": [p.name for p in WORKFLOW_DIR.glob("*.json")],
        "comfyui_url": os.getenv("COMFYUI_URL", "http://127.0.0.1:8188"),
        "env_configured": {
            "cloudflare_flux": bool(os.getenv("CLOUDFLARE_API_TOKEN") and os.getenv("CLOUDFLARE_ACCOUNT_ID")),
            "gemini_veo": bool(os.getenv("GEMINI_API_KEY")),
            "kling": bool(os.getenv("KLING_API_KEY")),
            "dreamina": bool(os.getenv("DREAMINA_API_KEY")),
            "groq": bool(os.getenv("GROQ_API_KEY")),
            "elevenlabs": bool(os.getenv("ELEVENLABS_API_KEY")),
        },
    }


@app.get("/api/media/{bucket}/{filename}")
def serve_media(bucket: str, filename: str):
    if bucket not in ALLOWED_BUCKETS:
        raise HTTPException(status_code=404, detail="Unknown media bucket")
    base = (DATA_DIR / bucket).resolve()
    target = (base / Path(filename).name).resolve()
    if not target.is_relative_to(base) or not target.exists():
        raise HTTPException(status_code=404, detail="Media file not found")
    return FileResponse(str(target))


@app.get("/api/studio/assets")
def list_studio_assets():
    assets = _read_json(ASSETS_FILE, [])
    uploads = sorted(
        [
            {"filename": p.name, "url": f"/api/media/uploads/{p.name}"}
            for p in (DATA_DIR / "uploads").iterdir()
            if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
        ],
        key=lambda x: x["filename"],
    )
    elements = _read_json(ELEMENTS_FILE, [])
    return {"assets": assets, "uploads": uploads, "elements": elements}


@app.post("/api/studio/upload-frame")
def upload_frame(req: UploadFrameRequest):
    saved = save_data_url(req.data_url, DATA_DIR / "uploads", prefix="ref")
    return {"ok": True, "filename": saved.name, "url": f"/api/media/uploads/{saved.name}"}


@app.post("/api/studio/elements")
def create_element(req: ElementRequest):
    items = _read_json(ELEMENTS_FILE, [])
    el = {
        "id": f"el_{uuid.uuid4().hex[:8]}",
        "name": req.name.strip()[:60],
        "role": req.role.strip()[:40],
        "dna": req.dna.strip()[:500],
        "voice": req.voice,
        "color": req.color,
        "image_url": f"/api/media/uploads/{Path(req.image_filename).name}" if req.image_filename else None,
        "image_filename": Path(req.image_filename).name if req.image_filename else None,
    }
    items.insert(0, el)
    _write_json(ELEMENTS_FILE, items[:50])
    return {"ok": True, "element": el, "elements": items}


@app.delete("/api/studio/elements/{el_id}")
def delete_element(el_id: str):
    items = _read_json(ELEMENTS_FILE, [])
    kept = [x for x in items if x.get("id") != el_id]
    _write_json(ELEMENTS_FILE, kept)
    return {"ok": True, "removed": len(items) - len(kept)}


@app.post("/api/studio/generate-shot")
async def studio_generate_shot(req: GenerateShotRequest):
    img_path: Optional[Path] = None
    if req.frame_data_url:
        img_path = save_data_url(req.frame_data_url, DATA_DIR / "uploads", prefix="frame")
    elif req.frame_filename:
        cand = DATA_DIR / "uploads" / Path(req.frame_filename).name
        if cand.exists():
            img_path = cand

    res = await render_single_shot(
        data_dir=DATA_DIR,
        prompt=req.prompt,
        style=req.style,
        aspect=req.aspect,
        camera=req.camera,
        grade=req.grade,
        duration=req.duration,
        dialogue=req.dialogue,
        voice=req.voice,
        speaker_name=req.speaker_name,
        image_path=img_path,
        use_audio_bed=req.use_audio_bed,
        burn_captions=req.burn_captions,
        seed=req.seed,
    )
    if not res.get("ok"):
        raise HTTPException(status_code=500, detail=res.get("error", "Render failed"))

    res["mode"] = req.mode
    res["model"] = req.model
    assets = _read_json(ASSETS_FILE, [])
    assets.insert(0, res)
    _write_json(ASSETS_FILE, assets[:100])
    return res


@app.post("/api/studio/download-reel/plan")
def studio_download_reel_plan(req: DownloadReelRequest):
    try:
        info = validate_reel_url(req.url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    cmd = " ".join(build_ytdlp_command(info["url"], quality=req.quality))
    return {"ok": True, "platform": info["platform"], "ytdlp_installed": has_ytdlp(), "command": cmd}


@app.post("/api/studio/download-reel")
def studio_download_reel(req: DownloadReelRequest):
    res = download_public_reel(DATA_DIR, req.url, quality=req.quality)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "Reel download failed"))
    assets = _read_json(ASSETS_FILE, [])
    assets.insert(0, res)
    _write_json(ASSETS_FILE, assets[:100])
    return res


@app.post("/api/studio/stitch")
def studio_stitch(req: StitchRequest):
    res = stitch_shots_to_movie(DATA_DIR, req.filenames, aspect=req.aspect)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "Stitch failed"))
    res["title"] = req.title
    res["prompt"] = f"Stitched {res['clip_count']} clips via Flow Scenebuilder"
    res["kind"] = "movie"
    assets = _read_json(ASSETS_FILE, [])
    assets.insert(0, res)
    _write_json(ASSETS_FILE, assets[:100])
    return res


@app.get("/api/providers")
def list_all_providers():
    return {"video": rotator.status(), "image": IMAGE_PROVIDERS, "audio": AUDIO_PROVIDERS}


@app.post("/api/providers/reset-daily")
def reset_daily():
    rotator.reset_daily()
    return {"ok": True, "video": rotator.status()}


@app.post("/api/pipelines/script")
async def pipeline_script(req: ScriptRequest):
    hook = await expand_with_groq_optional(req.topic, req.style, req.lang, req.scene_count) if req.use_groq else None
    project = expand_script(
        topic=req.topic, style=req.style, lang=req.lang, platform=req.platform,
        mood=req.mood, aspect=req.aspect, scene_count=req.scene_count, custom_hook=hook,
    )
    items = _read_json(PROJECTS_FILE, [])
    items.insert(0, project)
    _write_json(PROJECTS_FILE, items[:100])
    return project


@app.post("/api/pipelines/image")
async def pipeline_image(req: ImageRequest):
    return await generate_shot_image(req.prompt, DATA_DIR / "uploads" / f"{uuid.uuid4().hex[:8]}.png", req.width, req.height, req.seed)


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
    return await synthesize_dialogue(req.text, DATA_DIR / "uploads" / Path(req.filename).name, voice=req.voice)


@app.post("/api/pipelines/editor/plan")
def pipeline_editor_plan(req: EditPlanRequest):
    clips = [
        " ".join(image_to_clip_cmd(f"scene_{i+1:02d}.png", f"clip_{i+1:02d}.mp4", float(sc.get("duration", 5)), aspect=req.aspect, resolution=req.resolution, camera=sc.get("camera", "zoom-in"), grade=req.grade))
        for i, sc in enumerate(req.scenes)
    ]
    stitch = " ".join(stitch_movie_cmd("clips.txt", "final_movie.mp4", aspect=req.aspect, resolution=req.resolution, grade=req.grade, srt_path="captions.srt", bgm_path=req.bgm_path))
    return {"ffmpeg_installed": has_ffmpeg(), "srt": generate_srt(req.scenes), "clip_commands": clips, "stitch_command": stitch}


@app.get("/api/projects")
def get_projects():
    return {"projects": _read_json(PROJECTS_FILE, [])}


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: str):
    items = _read_json(PROJECTS_FILE, [])
    kept = [p for p in items if p.get("id") != project_id]
    _write_json(PROJECTS_FILE, kept)
    return {"ok": True, "removed": len(items) - len(kept)}
