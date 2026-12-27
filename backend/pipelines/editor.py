"""
editor.py — FFmpeg Auto-Editor, Multi-Clip Stitcher, SRT Burn-In, Color Grading & Upscale Pipeline.
Builds clean, zero-watermark local MP4 commands (never strips third-party protected watermarks).
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Tuple


ASPECT_RES: Dict[str, Dict[str, Tuple[int, int]]] = {
    "9:16": {"720p": (720, 1280), "1080p": (1080, 1920), "4k": (2160, 3840)},
    "16:9": {"720p": (1280, 720), "1080p": (1920, 1080), "4k": (3840, 2160)},
    "1:1": {"720p": (720, 720), "1080p": (1080, 1080), "4k": (2160, 2160)},
    "4:5": {"720p": (720, 900), "1080p": (1080, 1350), "4k": (1440, 1800)},
}

COLOR_GRADES: Dict[str, str] = {
    "none": "null",
    "teal_orange": "colorbalance=rs=0.06:gs=-0.02:bs=-0.08:rh=0.08:bh=-0.06,eq=contrast=1.08:saturation=1.12",
    "anime_vivid": "eq=contrast=1.10:saturation=1.35:brightness=0.02",
    "golden_epic": "colorbalance=rs=0.10:gs=0.05:bs=-0.09,eq=contrast=1.06:saturation=1.18",
    "cyber_neon": "colorbalance=rs=0.05:bs=0.12:gh=-0.04,eq=contrast=1.15:saturation=1.32",
    "noir_bw": "hue=s=0,eq=contrast=1.28:brightness=-0.03",
    "horror_cold": "colorbalance=rs=-0.06:bs=0.10,eq=contrast=1.18:saturation=0.62:brightness=-0.06",
}


def has_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None


def dims(aspect: str, resolution: str = "1080p") -> Tuple[int, int]:
    t = ASPECT_RES.get(aspect, ASPECT_RES["9:16"])
    return t.get(resolution, t["1080p"])


def image_to_clip_cmd(
    image_path: str,
    output_path: str,
    duration: float = 5.0,
    fps: int = 24,
    aspect: str = "9:16",
    resolution: str = "1080p",
    camera: str = "zoom-in",
    grade: str = "none",
) -> List[str]:
    w, h = dims(aspect, resolution)
    frames = max(1, int(round(duration * fps)))
    if camera == "zoom-out":
        zp = f"zoompan=z='if(lte(zoom,1.0),1.15,max(1.0,zoom-0.0012))':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps}"
    elif camera == "pan-right":
        zp = f"zoompan=z=1.12:d={frames}:x='(iw-iw/zoom)*(on/{frames})':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps}"
    elif camera == "pan-left":
        zp = f"zoompan=z=1.12:d={frames}:x='(iw-iw/zoom)*(1-on/{frames})':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps}"
    else:
        zp = f"zoompan=z='min(zoom+0.0012,1.16)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={w}x{h}:fps={fps}"
    g = COLOR_GRADES.get(grade, "null")
    return [
        "ffmpeg", "-y", "-loop", "1", "-i", image_path,
        "-vf", f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},{zp},{g},format=yuv420p",
        "-t", f"{duration:.2f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        output_path,
    ]


def stitch_movie_cmd(
    concat_file: str,
    output_path: str,
    aspect: str = "9:16",
    resolution: str = "1080p",
    grade: str = "none",
    srt_path: str = "captions.srt",
    bgm_path: str = "",
) -> List[str]:
    w, h = dims(aspect, resolution)
    vf = [f"scale={w}:{h}:force_original_aspect_ratio=increase", f"crop={w}:{h}"]
    if grade in COLOR_GRADES and grade != "none":
        vf.append(COLOR_GRADES[grade])
    if srt_path:
        vf.append(f"subtitles='{srt_path}':force_style='FontSize=18,Bold=1,Outline=2'")
    vf.append("format=yuv420p")

    cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_file]
    if bgm_path:
        cmd += ["-stream_loop", "-1", "-i", bgm_path]
    cmd += ["-vf", ",".join(vf)]
    if bgm_path:
        cmd += [
            "-filter_complex", "[1:a]volume=0.22[bgm];[0:a][bgm]amix=inputs=2:duration=first[aout]",
            "-map", "0:v", "-map", "[aout]",
        ]
    cmd += ["-c:v", "libx264", "-crf", "19", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", output_path]
    return cmd


def generate_srt(scenes: List[Dict]) -> str:
    def _ts(s: float) -> str:
        ms = round((s % 1) * 1000)
        tot = int(s)
        return f"{tot // 3600:02d}:{(tot % 3600) // 60:02d}:{tot % 60:02d},{ms:03d}"

    t = 0.0
    blocks = []
    for i, sc in enumerate(scenes, start=1):
        start, end = t, t + float(sc.get("duration", 5))
        t = end
        blocks.append(f"{i}\n{_ts(start)} --> {_ts(end)}\n{sc.get('speaker_name', 'Host')}: {sc.get('dialogue', '')}\n")
    return "\n".join(blocks)


def run_cmd(cmd: List[str], cwd: Path) -> Dict:
    if not has_ffmpeg():
        return {"ok": False, "error": "ffmpeg not installed", "command": " ".join(cmd)}
    p = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, check=False)
    return {"ok": p.returncode == 0, "stderr": p.stderr[-1000:], "command": " ".join(cmd)}
