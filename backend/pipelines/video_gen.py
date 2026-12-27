"""
video_gen.py — Multi-Provider Video Generation & Smart Round-Robin Free Rotator.
Handles both:
  - Daily free-tier cloud providers (Google Flow/Veo 3.1, Dreamina/Seedance 2.0/2.5,
    Kling AI, Hailuo MiniMax, Runway, fal.ai MiniMax H3, Pika/PixVerse/Luma)
  - Truly unlimited self-hosted open-source GPU workers (Wan 2.2, LTX-2.5, HunyuanVideo 1.5)
    via ComfyUI API workflow dispatch.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, asdict
from datetime import date
from pathlib import Path
from threading import Lock
from typing import Dict, List, Optional


@dataclass
class VideoProvider:
    id: str
    name: str
    tier: str  # "free_cloud" | "local_gpu" | "builtin"
    free_allowance: str
    daily_limit: int
    cost_per_clip: int
    reset_period: str  # "daily" | "one-time" | "unlimited"
    native_audio: bool
    strength: str
    catch: str
    env_key: str


VIDEO_PROVIDERS: List[VideoProvider] = [
    VideoProvider("google_flow_veo", "Google Flow (Veo 3.1 / Omni Flash)", "free_cloud", "50 credits/day (~4-5 clips, 4-8s)", 50, 10, "daily", True, "Best quality + native audio", "Short clips, SynthID mark", "GEMINI_API_KEY"),
    VideoProvider("dreamina_seedance", "Dreamina (Seedance 2.0/2.5)", "free_cloud", "120 credits/day (US accts)", 120, 20, "daily", True, "Up to 30s + audio", "Watermark on free tier", "DREAMINA_API_KEY"),
    VideoProvider("kling_ai", "Kling AI", "free_cloud", "Daily free credits", 66, 10, "daily", False, "Realistic motion, longer clips", "Watermark, non-commercial", "KLING_API_KEY"),
    VideoProvider("hailuo_minimax", "Hailuo AI (MiniMax)", "free_cloud", "Free trial/daily credits", 30, 10, "daily", False, "Natural physics & fighting motion", "Queue + watermark", "MINIMAX_API_KEY"),
    VideoProvider("runway", "Runway Gen", "free_cloud", "125 one-time credits", 125, 25, "one-time", False, "Strong camera control & editor", "One-time starter grant", "RUNWAY_API_KEY"),
    VideoProvider("fal_minimax_h3", "fal.ai MiniMax H3", "free_cloud", "Limited free runs (5s + audio)", 20, 10, "daily", True, "Fast clip with sound", "Limited free runs", "FAL_KEY"),
    VideoProvider("pika_pixverse_luma", "Pika / PixVerse / Luma", "free_cloud", "Daily/starter credits", 40, 10, "daily", False, "Viral social effects", "Short + watermark", "PIXVERSE_API_KEY"),
    VideoProvider("local_wan22", "Wan 2.2 (ComfyUI, 5B/14B)", "local_gpu", "Unlimited (own/RunPod GPU)", 0, 0, "unlimited", False, "Apache 2.0, realistic & anime", "Needs 8-24GB+ VRAM GPU", "COMFYUI_URL"),
    VideoProvider("local_ltx25", "LTX-2.5 (ComfyUI + Audio)", "local_gpu", "Unlimited (own/RunPod GPU)", 0, 0, "unlimited", True, "Multi-shot + native audio", "Needs 12-24GB+ VRAM GPU", "COMFYUI_URL"),
    VideoProvider("local_hunyuan15", "HunyuanVideo 1.5 (Local)", "local_gpu", "Unlimited (own GPU)", 0, 0, "unlimited", False, "Strong cinematic lighting", "High VRAM (16-24GB+)", "COMFYUI_URL"),
    VideoProvider("builtin_ffmpeg", "Built-in FFmpeg Ken Burns", "builtin", "Unlimited (CPU, $0)", 0, 0, "unlimited", False, "Zero GPU, zero watermark", "Still-to-motion animation", ""),
]


class VideoQueueRotator:
    def __init__(self) -> None:
        self._lock = Lock()
        self.providers: Dict[str, VideoProvider] = {p.id: p for p in VIDEO_PROVIDERS}
        self._used: Dict[str, int] = {p.id: 0 for p in VIDEO_PROVIDERS}
        self._cursor = 0
        self._day = date.today().isoformat()

    def _check_reset(self) -> None:
        today = date.today().isoformat()
        if today != self._day:
            self.reset_daily()
            self._day = today

    def reset_daily(self) -> None:
        for pid, spec in self.providers.items():
            if spec.reset_period == "daily":
                self._used[pid] = 0

    def status(self) -> List[Dict]:
        with self._lock:
            self._check_reset()
            rows = []
            for p in self.providers.values():
                rem = None if p.reset_period == "unlimited" else max(0, p.daily_limit - self._used.get(p.id, 0))
                row = asdict(p)
                row.update({"used": self._used.get(p.id, 0), "remaining": rem})
                rows.append(row)
            return rows

    def pick_next(self, prefer_local: bool = False, require_audio: bool = False) -> VideoProvider:
        with self._lock:
            self._check_reset()
            pool = [p for p in self.providers.values() if not require_audio or p.native_audio]
            if prefer_local:
                pool.sort(key=lambda x: 0 if x.tier in ("local_gpu", "builtin") else 1)
            eligible = [
                p for p in pool
                if p.reset_period == "unlimited" or (p.daily_limit - self._used.get(p.id, 0)) >= p.cost_per_clip
            ]
            active_pool = eligible or [self.providers["builtin_ffmpeg"]]
            chosen = active_pool[self._cursor % len(active_pool)]
            self._cursor += 1
            if chosen.reset_period != "unlimited":
                self._used[chosen.id] = self._used.get(chosen.id, 0) + chosen.cost_per_clip
            return chosen


async def dispatch_comfyui_video(
    workflow_path: Path,
    prompt_text: str,
    width: int = 720,
    height: int = 1280,
    seed: Optional[int] = None,
) -> Dict:
    """Dispatches Wan 2.2 or LTX-2.5 workflow JSON to local or RunPod ComfyUI server."""
    base_url = os.getenv("COMFYUI_URL", "http://127.0.0.1:8188").rstrip("/")
    wf = json.loads(workflow_path.read_text(encoding="utf-8"))
    if "6" in wf and "inputs" in wf["6"]:
        wf["6"]["inputs"]["text"] = prompt_text
    if "8" in wf and "inputs" in wf["8"]:
        wf["8"]["inputs"]["width"] = width
        wf["8"]["inputs"]["height"] = height
    if seed is not None and "9" in wf and "inputs" in wf["9"] and "seed" in wf["9"]["inputs"]:
        wf["9"]["inputs"]["seed"] = seed
    try:
        import httpx
        async with httpx.AsyncClient(timeout=30.0) as client:
            r = await client.post(f"{base_url}/prompt", json={"prompt": wf})
            if r.status_code != 200:
                return {"ok": False, "error": r.text[:400]}
            return {"ok": True, "comfyui_response": r.json()}
    except Exception as exc:
        return {
            "ok": False,
            "error": f"ComfyUI unreachable at {base_url}. Run ComfyUI locally or point COMFYUI_URL to RunPod/Vast.ai ({exc}).",
        }
