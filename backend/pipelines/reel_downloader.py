"""
reel_downloader.py — Safe Public Reel / Short / Video Downloader (Instagram, YouTube, Facebook).
Uses yt-dlp strictly for public URLs without cookies, DRM, or bot-check bypassing.
Respect platform terms and creator copyrights when downloading or remixing content.
"""

from __future__ import annotations

import shutil
import subprocess
import uuid
from pathlib import Path
from typing import Dict, Optional
from urllib.parse import urlparse

from pipelines.editor import has_ffmpeg, run_cmd
from pipelines.studio_render import probe_duration

ALLOWED_HOSTS = {
    "youtube.com": "YouTube",
    "www.youtube.com": "YouTube",
    "m.youtube.com": "YouTube",
    "youtu.be": "YouTube",
    "instagram.com": "Instagram",
    "www.instagram.com": "Instagram",
    "facebook.com": "Facebook",
    "www.facebook.com": "Facebook",
    "m.facebook.com": "Facebook",
    "fb.watch": "Facebook",
}

FORMAT_SELECTORS = {
    "best_mp4": "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
    "1080p": "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080][ext=mp4]/best[height<=1080]",
    "720p": "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720][ext=mp4]/best[height<=720]",
    "audio_mp3": "bestaudio/best",
}


def validate_reel_url(url: str) -> Dict[str, str]:
    """Validates scheme and hostname against strict IG/YT/FB allowlist (prevents SSRF)."""
    cleaned = (url or "").strip()
    if not cleaned:
        raise ValueError("Please enter a reel or video URL.")
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only http:// or https:// URLs are allowed.")
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_HOSTS:
        raise ValueError(
            "Only public Instagram, YouTube, or Facebook URLs are supported "
            "(instagram.com, youtube.com, youtu.be, facebook.com, fb.watch)."
        )
    if not parsed.path or parsed.path == "/":
        raise ValueError("Please paste the direct link to a Reel, Short, or video.")
    return {"url": cleaned, "host": host, "platform": ALLOWED_HOSTS[host]}


def has_ytdlp() -> bool:
    return shutil.which("yt-dlp") is not None


def build_ytdlp_command(url: str, quality: str = "1080p", out_template: str = "reel_%(id)s.%(ext)s") -> list[str]:
    info = validate_reel_url(url)
    fmt = FORMAT_SELECTORS.get(quality, FORMAT_SELECTORS["1080p"])
    if quality == "audio_mp3":
        return [
            "yt-dlp", "--no-playlist", "--no-warnings", "--restrict-filenames",
            "--max-filesize", "200M",
            "-f", fmt, "-x", "--audio-format", "mp3",
            "-o", out_template,
            info["url"],
        ]
    return [
        "yt-dlp", "--no-playlist", "--no-warnings", "--restrict-filenames",
        "--max-filesize", "200M",
        "-f", fmt,
        "--merge-output-format", "mp4",
        "-o", out_template,
        info["url"],
    ]


def download_public_reel(
    data_dir: Path,
    url: str,
    quality: str = "1080p",
) -> Dict:
    try:
        info = validate_reel_url(url)
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}

    if not has_ytdlp():
        cmd = " ".join(build_ytdlp_command(info["url"], quality=quality))
        return {
            "ok": False,
            "error": "yt-dlp is not installed on this server. Run: pip install yt-dlp",
            "command": cmd,
        }

    dl_id = uuid.uuid4().hex[:8]
    renders = data_dir / "renders"
    thumbs = data_dir / "thumbs"
    renders.mkdir(parents=True, exist_ok=True)
    thumbs.mkdir(parents=True, exist_ok=True)

    ext_glob = "mp3" if quality == "audio_mp3" else "mp4"
    out_template = str(renders / f"reel_{dl_id}.%(ext)s")
    cmd = build_ytdlp_command(info["url"], quality=quality, out_template=out_template)

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=False)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Download timed out after 120 seconds.", "command": " ".join(cmd)}

    matches = sorted(renders.glob(f"reel_{dl_id}.*"))
    target: Optional[Path] = next((m for m in matches if m.suffix.lower() == f".{ext_glob}"), matches[0] if matches else None)
    if proc.returncode != 0 or not target or not target.exists():
        err_tail = (proc.stderr or proc.stdout or "Download failed")[-500:].strip()
        return {
            "ok": False,
            "error": err_tail or "Could not download this URL (may be private, login-walled, or blocked).",
            "platform": info["platform"],
            "command": " ".join(cmd),
        }

    thumb_url = None
    if target.suffix.lower() in (".mp4", ".webm", ".mkv") and has_ffmpeg():
        tp = thumbs / f"thumb_reel_{dl_id}.jpg"
        r_t = run_cmd(["ffmpeg", "-y", "-i", str(target), "-frames:v", "1", "-q:v", "3", str(tp)], renders)
        if r_t.get("ok") and tp.exists():
            thumb_url = f"/api/media/thumbs/{tp.name}"

    return {
        "ok": True,
        "id": f"reel_{dl_id}",
        "filename": target.name,
        "video_url": f"/api/media/renders/{target.name}",
        "thumb_url": thumb_url,
        "duration": round(probe_duration(target, 0.0), 2),
        "size_bytes": target.stat().st_size,
        "platform": info["platform"],
        "quality": quality,
        "source_url": info["url"],
        "kind": "audio" if quality == "audio_mp3" else "download",
        "title": f"{info['platform']} Reel ({target.name})",
    }
