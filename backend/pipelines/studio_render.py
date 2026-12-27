"""
studio_render.py — Real Local End-to-End MP4 Renderer (Kling AI / Google Flow UX Backend).
Produces genuine H.264/AAC MP4 shots with:
  - Start Frame / Element reference OR Cloudflare FLUX OR procedural atmospheric Pillow keyframe
  - Real multi-character Edge-TTS voiceovers (hi-IN-SwaraNeural, hi-IN-MadhurNeural, en-US-*, etc.)
  - FFmpeg Ken Burns camera presets (dolly-in, pull-back, pan-left, pan-right, shake) + Color Grade
  - Bottom-third crisp burned-in captions + subtle cinematic rain/sub-bass bed
  - Unlimited-length Scenebuilder multi-clip MP4 stitching
"""

from __future__ import annotations

import base64
import math
import random
import subprocess
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from pipelines.audio_gen import synthesize_dialogue
from pipelines.editor import dims, has_ffmpeg, image_to_clip_cmd, run_cmd
from pipelines.image_gen import generate_image_cloudflare

STYLE_PALETTES: Dict[str, Tuple[Tuple[int, int, int], Tuple[int, int, int], Tuple[int, int, int]]] = {
    "action_fight": ((10, 7, 15), (55, 16, 26), (249, 115, 22)),
    "movie_trailer": ((9, 12, 24), (30, 44, 68), (245, 158, 11)),
    "cinematic": ((11, 16, 32), (45, 27, 46), (245, 158, 11)),
    "anime": ((15, 23, 42), (59, 7, 100), (56, 189, 248)),
    "cyberpunk": ((5, 8, 22), (28, 10, 56), (34, 211, 238)),
    "pixar3d": ((16, 37, 66), (27, 73, 101), (251, 191, 36)),
    "mythology": ((31, 13, 6), (78, 28, 8), (250, 204, 21)),
    "horror": ((6, 6, 9), (28, 12, 18), (239, 68, 68)),
    "documentary": ((18, 22, 28), (44, 42, 36), (214, 178, 110)),
    "desi": ((28, 18, 36), (68, 30, 48), (251, 146, 60)),
}


def render_procedural_keyframe(
    out_path: Path,
    prompt: str,
    style: str = "cinematic",
    aspect: str = "9:16",
    seed: int = 42,
) -> Path:
    """Creates a clean atmospheric cinematic keyframe using Pillow (zero network/GPU needed)."""
    from PIL import Image, ImageDraw, ImageFilter

    w, h = dims(aspect, "720p")
    top, mid, acc = STYLE_PALETTES.get(style, STYLE_PALETTES["cinematic"])
    rng = random.Random(seed)

    img = Image.new("RGBA", (w, h), (*top, 255))
    draw = ImageDraw.Draw(img)

    # Vertical cinematic sky gradient
    for y in range(h):
        t = y / max(1, h - 1)
        if t < 0.62:
            k = t / 0.62
            r = int(top[0] + (mid[0] - top[0]) * k)
            g = int(top[1] + (mid[1] - top[1]) * k)
            b = int(top[2] + (mid[2] - top[2]) * k)
        else:
            k = (t - 0.62) / 0.38
            r = int(mid[0] * (1 - k * 0.85))
            g = int(mid[1] * (1 - k * 0.85))
            b = int(mid[2] * (1 - k * 0.85))
        draw.line([(0, y), (w, y)], fill=(r, g, b, 255))

    # Glowing atmospheric orb / sun / portal
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    ox = int(w * (0.3 + rng.random() * 0.4))
    oy = int(h * 0.28)
    rad = int(min(w, h) * 0.24)
    gd.ellipse((ox - rad, oy - rad, ox + rad, oy + rad), fill=(*acc, 110))
    gd.ellipse((ox - rad // 2, oy - rad // 2, ox + rad // 2, oy + rad // 2), fill=(255, 240, 210, 140))
    glow = glow.filter(ImageFilter.GaussianBlur(radius=max(18, rad // 3)))
    img = Image.alpha_composite(img, glow)

    # Skyline / mountain silhouette
    sil = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sil)
    if style in ("cyberpunk", "action_fight", "movie_trailer"):
        x = 0
        while x < w:
            bw = rng.randint(max(30, w // 18), max(60, w // 7))
            bh = rng.randint(int(h * 0.18), int(h * 0.44))
            sd.rectangle((x, h - bh, x + bw - 4, h), fill=(7, 9, 16, 235))
            # Neon windows
            for _ in range(rng.randint(2, 6)):
                wx = rng.randint(x + 6, max(x + 8, x + bw - 14))
                wy = rng.randint(h - bh + 10, h - 40)
                sd.rectangle((wx, wy, wx + 6, wy + 12), fill=(*acc, rng.randint(80, 170)))
            x += bw
    else:
        pts = [(0, h)]
        for i in range(0, 13):
            px = int(i / 12 * w)
            py = int(h * (0.58 + 0.12 * math.sin(i * 1.4 + seed)))
            pts.append((px, py))
        pts.append((w, h))
        sd.polygon(pts, fill=(6, 8, 14, 235))

    # Heroic center silhouette
    cx, cy = w // 2, int(h * 0.62)
    hr = int(min(w, h) * 0.055)
    sd.ellipse((cx - hr, cy - int(h * 0.14) - hr, cx + hr, cy - int(h * 0.14) + hr), fill=(5, 6, 12, 245))
    sd.polygon([
        (cx - int(min(w, h) * 0.17), h),
        (cx - int(min(w, h) * 0.11), cy - int(h * 0.07)),
        (cx + int(min(w, h) * 0.11), cy - int(h * 0.07)),
        (cx + int(min(w, h) * 0.17), h),
    ], fill=(5, 6, 12, 245))
    # Subtle rim eyes
    er = max(3, hr // 7)
    sd.ellipse((cx - er * 3, cy - int(h * 0.14) - er, cx - er, cy - int(h * 0.14) + er), fill=(*acc, 230))
    sd.ellipse((cx + er, cy - int(h * 0.14) - er, cx + er * 3, cy - int(h * 0.14) + er), fill=(*acc, 230))
    img = Image.alpha_composite(img, sil)

    # Rain / embers / bokeh layer
    fx = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fx)
    for _ in range(48):
        px, py = rng.randint(0, w), rng.randint(0, h)
        if style in ("cyberpunk", "action_fight", "horror"):
            fd.line([(px, py), (px - 6, py + 26)], fill=(210, 235, 255, rng.randint(35, 95)), width=2)
        else:
            pr = rng.randint(4, 18)
            fd.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(*acc, rng.randint(25, 70)))
    img = Image.alpha_composite(img, fx)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_path, quality=92)
    return out_path


def probe_duration(path: Path, fallback: float = 5.0) -> float:
    try:
        pr = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            capture_output=True, text=True, check=False,
        )
        val = float(pr.stdout.strip())
        return val if val > 0.2 else fallback
    except Exception:
        return fallback


def save_data_url(data_url: str, out_dir: Path, prefix: str = "frame") -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    header, b64 = data_url.split(",", 1) if "," in data_url else ("", data_url)
    ext = ".png"
    if "jpeg" in header or "jpg" in header:
        ext = ".jpg"
    elif "webp" in header:
        ext = ".webp"
    path = out_dir / f"{prefix}_{uuid.uuid4().hex[:8]}{ext}"
    path.write_bytes(base64.b64decode(b64))
    return path


def _srt_ts(s: float) -> str:
    ms = round((s % 1) * 1000)
    tot = int(s)
    return f"{tot // 3600:02d}:{(tot % 3600) // 60:02d}:{tot % 60:02d},{ms:03d}"


async def render_single_shot(
    data_dir: Path,
    prompt: str,
    style: str = "action_fight",
    aspect: str = "9:16",
    camera: str = "zoom-in",
    grade: str = "teal_orange",
    duration: float = 5.0,
    dialogue: str = "",
    voice: str = "hi-IN-SwaraNeural",
    speaker_name: str = "Narrator",
    image_path: Optional[Path] = None,
    use_audio_bed: bool = True,
    burn_captions: bool = True,
    seed: Optional[int] = None,
) -> Dict:
    if not has_ffmpeg():
        return {"ok": False, "error": "ffmpeg is not installed on the backend host."}

    shot_id = uuid.uuid4().hex[:8]
    work = data_dir / "work" / shot_id
    renders = data_dir / "renders"
    work.mkdir(parents=True, exist_ok=True)
    renders.mkdir(parents=True, exist_ok=True)
    seed_val = seed if seed is not None else random.randint(1000, 999999)

    # 1) Keyframe source
    frame_source = "uploaded_frame"
    if image_path and image_path.exists():
        kf = image_path
    else:
        kf = work / "keyframe.png"
        cf_res = await generate_image_cloudflare(prompt, kf)
        if cf_res.get("ok") and kf.exists():
            frame_source = "cloudflare_flux"
        else:
            render_procedural_keyframe(kf, prompt, style=style, aspect=aspect, seed=seed_val)
            frame_source = "procedural_canvas"

    # 2) Optional Voiceover TTS
    voice_path: Optional[Path] = None
    voice_provider = "none"
    eff_dur = max(2.5, min(30.0, float(duration)))
    if dialogue.strip():
        vp = work / "voice.mp3"
        tts_res = await synthesize_dialogue(dialogue.strip(), vp, voice=voice)
        if tts_res.get("ok") and vp.exists() and vp.stat().st_size > 100:
            voice_path = vp
            voice_provider = tts_res.get("provider", "edge_tts")
            eff_dur = max(eff_dur, round(probe_duration(vp, eff_dur) + 0.6, 2))

    # 3) Animate frame -> video clip (Ken Burns + Color Grade)
    clip_raw = work / "clip_raw.mp4"
    cmd_vid = image_to_clip_cmd(
        image_path=str(kf),
        output_path=str(clip_raw),
        duration=eff_dur,
        fps=24,
        aspect=aspect,
        resolution="720p",
        camera=camera,
        grade=grade,
    )
    r_v = run_cmd(cmd_vid, work)
    if not r_v["ok"]:
        return {"ok": False, "error": r_v.get("stderr", "FFmpeg video render failed")}

    # 4) Burn optional bottom-third subtitles
    video_ready = clip_raw
    if burn_captions and dialogue.strip():
        srt = work / "cap.srt"
        srt.write_text(f"1\n00:00:00,000 --> {_srt_ts(eff_dur)}\n{speaker_name}: {dialogue.strip()}\n", encoding="utf-8")
        subbed = work / "clip_sub.mp4"
        r_s = run_cmd([
            "ffmpeg", "-y", "-i", str(clip_raw),
            "-vf", "subtitles='cap.srt':force_style='FontSize=11,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=1.5,Bold=1,MarginV=32,MarginL=22,MarginR=22'",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            str(subbed),
        ], work)
        if r_s["ok"] and subbed.exists():
            video_ready = subbed

    # 5) Mix audio bed + voiceover -> final playable MP4
    out_mp4 = renders / f"shot_{shot_id}.mp4"
    if use_audio_bed:
        bgm = work / "bgm.wav"
        run_cmd([
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"aevalsrc=0.10*sin(2*PI*55*t)+0.05*sin(2*PI*110*t)*(0.5+0.5*sin(2*PI*1.1*t)):s=44100:d={eff_dur:.2f}",
            "-f", "lavfi", "-i", f"anoisesrc=color=pink:amplitude=0.04:duration={eff_dur:.2f}",
            "-filter_complex", "[1:a]lowpass=f=1700,highpass=f=220[rain];[0:a][rain]amix=inputs=2:duration=first[out]",
            "-map", "[out]", str(bgm),
        ], work)
        if voice_path:
            r_fin = run_cmd([
                "ffmpeg", "-y", "-i", str(video_ready), "-i", str(bgm), "-i", str(voice_path),
                "-filter_complex", "[2:a]adelay=150|150,volume=1.35[v];[1:a][v]amix=inputs=2:duration=first:normalize=0[aout]",
                "-map", "0:v", "-map", "[aout]",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                str(out_mp4),
            ], work)
        else:
            r_fin = run_cmd([
                "ffmpeg", "-y", "-i", str(video_ready), "-i", str(bgm),
                "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart",
                str(out_mp4),
            ], work)
    elif voice_path:
        r_fin = run_cmd([
            "ffmpeg", "-y", "-i", str(video_ready), "-i", str(voice_path),
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ], work)
    else:
        r_fin = run_cmd([
            "ffmpeg", "-y", "-i", str(video_ready),
            "-f", "lavfi", "-i", f"anullsrc=r=44100:cl=mono",
            "-c:v", "copy", "-c:a", "aac", "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ], work)

    if not r_fin["ok"] or not out_mp4.exists():
        return {"ok": False, "error": r_fin.get("stderr", "Audio mux failed")}

    # Save thumbnail preview copy
    thumbs = data_dir / "thumbs"
    thumbs.mkdir(parents=True, exist_ok=True)
    thumb_path = thumbs / f"thumb_{shot_id}.jpg"
    run_cmd(["ffmpeg", "-y", "-i", str(out_mp4), "-frames:v", "1", "-q:v", "3", str(thumb_path)], work)

    return {
        "ok": True,
        "id": f"shot_{shot_id}",
        "filename": out_mp4.name,
        "video_url": f"/api/media/renders/{out_mp4.name}",
        "thumb_url": f"/api/media/thumbs/{thumb_path.name}" if thumb_path.exists() else None,
        "duration": round(probe_duration(out_mp4, eff_dur), 2),
        "size_bytes": out_mp4.stat().st_size,
        "frame_source": frame_source,
        "voice_provider": voice_provider,
        "prompt": prompt,
        "dialogue": dialogue,
        "speaker_name": speaker_name,
        "style": style,
        "aspect": aspect,
        "camera": camera,
        "grade": grade,
        "seed": seed_val,
    }


def stitch_shots_to_movie(data_dir: Path, shot_filenames: List[str], aspect: str = "9:16") -> Dict:
    """Google Flow Scenebuilder: seamlessly stitches any number of rendered MP4 shots into one movie."""
    if not has_ffmpeg():
        return {"ok": False, "error": "ffmpeg not installed"}
    renders = data_dir / "renders"
    valid_paths: List[Path] = []
    for name in shot_filenames:
        safe = Path(name).name
        p = renders / safe
        if p.exists() and p.is_file():
            valid_paths.append(p)
    if not valid_paths:
        return {"ok": False, "error": "No valid shot MP4 files found to stitch."}

    movie_id = uuid.uuid4().hex[:8]
    work = data_dir / "work" / f"stitch_{movie_id}"
    work.mkdir(parents=True, exist_ok=True)
    w, h = dims(aspect, "720p")

    # Normalize every clip to matching codec/resolution/sample rate before concat
    norm_paths: List[Path] = []
    for i, vp in enumerate(valid_paths):
        np = work / f"norm_{i:02d}.mp4"
        r = run_cmd([
            "ffmpeg", "-y", "-i", str(vp),
            "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=24,format=yuv420p",
            "-c:v", "libx264", "-preset", "fast", "-crf", "20",
            "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
            str(np),
        ], work)
        if not r["ok"]:
            return {"ok": False, "error": r.get("stderr", f"Failed normalizing {vp.name}")}
        norm_paths.append(np)

    concat_txt = work / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p.name}'" for p in norm_paths) + "\n", encoding="utf-8")
    out_movie = renders / f"movie_{movie_id}.mp4"
    r_cat = run_cmd([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt),
        "-c", "copy", "-movflags", "+faststart", str(out_movie),
    ], work)
    if not r_cat["ok"] or not out_movie.exists():
        return {"ok": False, "error": r_cat.get("stderr", "Concat stitch failed")}

    return {
        "ok": True,
        "id": f"movie_{movie_id}",
        "filename": out_movie.name,
        "video_url": f"/api/media/renders/{out_movie.name}",
        "duration": round(probe_duration(out_movie, 0.0), 2),
        "size_bytes": out_movie.stat().st_size,
        "clip_count": len(norm_paths),
        "aspect": aspect,
    }
