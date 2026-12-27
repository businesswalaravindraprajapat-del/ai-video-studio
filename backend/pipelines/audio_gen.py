"""
audio_gen.py — Voiceover (TTS), Music/BGM & SFX Pipeline.
Supports:
  - Free unlimited Edge-TTS (Hindi / Hinglish / English multi-character voices)
  - Optional ElevenLabs TTS (free monthly credits)
  - Stable Audio (50 credits/month + commercial downloads) & Suno (50 credits/day) metadata
  - Local open-source music pointers: ACE-Step, YuE, MusicGen
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List


AUDIO_PROVIDERS: List[Dict] = [
    {"id": "edge_tts", "name": "Edge-TTS (Free Multi-Voice)", "allowance": "Unlimited (hi-IN, en-IN, en-US)", "commercial": "Check MS terms"},
    {"id": "stable_audio", "name": "Stable Audio", "allowance": "50 credits/month + commercial", "commercial": "Yes"},
    {"id": "suno", "name": "Suno", "allowance": "50 credits/day (vocal songs)", "commercial": "Paid only"},
    {"id": "elevenlabs", "name": "ElevenLabs TTS", "allowance": "Free monthly character quota", "commercial": "Attribution / paid"},
    {"id": "local_music", "name": "ACE-Step / YuE / MusicGen", "allowance": "Unlimited (local GPU)", "commercial": "Open license"},
]


async def synthesize_voice_edge(text: str, out_path: Path, voice: str = "hi-IN-MadhurNeural") -> Dict:
    try:
        import edge_tts  # type: ignore
    except ImportError:
        return {
            "ok": False,
            "provider": "edge_tts",
            "error": "edge-tts not installed. Run: pip install edge-tts",
        }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    comm = edge_tts.Communicate(text=text, voice=voice)
    await comm.save(str(out_path))
    return {"ok": True, "provider": "edge_tts", "path": str(out_path), "voice": voice}


async def synthesize_voice_elevenlabs(text: str, out_path: Path, voice_id: str = "21m00Tcm4TlvDq8ikWAM") -> Dict:
    api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        return {"ok": False, "provider": "elevenlabs", "error": "ELEVENLABS_API_KEY not configured in .env"}
    try:
        import httpx
    except ImportError:
        return {"ok": False, "provider": "elevenlabs", "error": "Install httpx to call ElevenLabs API"}
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    async with httpx.AsyncClient(timeout=45.0) as client:
        r = await client.post(
            url,
            headers={"xi-api-key": api_key, "Content-Type": "application/json"},
            json={"text": text, "model_id": "eleven_multilingual_v2"},
        )
        if r.status_code != 200:
            return {"ok": False, "provider": "elevenlabs", "error": r.text[:400]}
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(r.content)
        return {"ok": True, "provider": "elevenlabs", "path": str(out_path)}


async def synthesize_dialogue(text: str, out_path: Path, voice: str = "hi-IN-MadhurNeural") -> Dict:
    if os.getenv("ELEVENLABS_API_KEY"):
        res = await synthesize_voice_elevenlabs(text, out_path)
        if res.get("ok"):
            return res
    return await synthesize_voice_edge(text, out_path, voice=voice)
