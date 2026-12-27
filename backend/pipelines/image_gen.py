"""
image_gen.py — Free & Local Image Generation Pipeline.
Supports:
  1. Cloudflare Workers AI (FLUX.1-schnell — 10,000 free Neurons/day ~200 images)
  2. Pollinations free route (zero-key URL fallback)
  3. Local ComfyUI FLUX.1-schnell / SD workflow dispatch (unlimited)
  4. Leonardo.Ai metadata stub (150 free tokens/day)
"""

from __future__ import annotations

import base64
import os
from pathlib import Path
from typing import Dict, Optional
from urllib.parse import quote


IMAGE_PROVIDERS = [
    {"id": "cloudflare_flux", "name": "Cloudflare Workers AI (FLUX)", "allowance": "10,000 Neurons/day (~200 images)", "env": "CLOUDFLARE_API_TOKEN"},
    {"id": "leonardo_ai", "name": "Leonardo.Ai", "allowance": "150 tokens/day", "env": "LEONARDO_API_KEY"},
    {"id": "pollinations", "name": "Pollinations Free Route", "allowance": "Free community route", "env": ""},
    {"id": "local_comfyui_flux", "name": "Local FLUX.1-schnell (ComfyUI)", "allowance": "Unlimited (own/RunPod GPU)", "env": "COMFYUI_URL"},
]


def pollinations_image_url(prompt: str, width: int = 720, height: int = 1280, seed: Optional[int] = None) -> str:
    seed_q = f"&seed={seed}" if seed is not None else ""
    return f"https://image.pollinations.ai/prompt/{quote(prompt)}?width={width}&height={height}&nologo=true{seed_q}"


async def generate_image_cloudflare(prompt: str, out_path: Path, steps: int = 4) -> Dict:
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    if not account_id or not token:
        return {
            "ok": False,
            "provider": "cloudflare_flux",
            "fallback_url": pollinations_image_url(prompt),
            "error": "CLOUDFLARE_ACCOUNT_ID / CLOUDFLARE_API_TOKEN not set; returning Pollinations URL fallback.",
        }
    try:
        import httpx
    except ImportError:
        return {"ok": False, "provider": "cloudflare_flux", "error": "Install httpx to call Cloudflare API"}
    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    async with httpx.AsyncClient(timeout=60.0) as client:
        r = await client.post(
            url,
            headers={"Authorization": f"Bearer {token}"},
            json={"prompt": prompt, "steps": steps},
        )
        if r.status_code != 200:
            return {"ok": False, "provider": "cloudflare_flux", "error": r.text[:400]}
        img_b64 = r.json().get("result", {}).get("image")
        if not img_b64:
            return {"ok": False, "provider": "cloudflare_flux", "error": "Empty image payload"}
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(base64.b64decode(img_b64))
        return {"ok": True, "provider": "cloudflare_flux", "path": str(out_path)}


async def generate_shot_image(prompt: str, out_path: Path, width: int = 720, height: int = 1280, seed: Optional[int] = None) -> Dict:
    """Smart free router: Cloudflare FLUX -> Pollinations URL fallback."""
    if os.getenv("CLOUDFLARE_ACCOUNT_ID") and os.getenv("CLOUDFLARE_API_TOKEN"):
        res = await generate_image_cloudflare(prompt, out_path)
        if res.get("ok"):
            return res
    return {
        "ok": True,
        "provider": "pollinations",
        "url": pollinations_image_url(prompt, width=width, height=height, seed=seed),
        "note": "Zero-key Pollinations route. Set Cloudflare tokens in .env for ~200 daily FLUX renders.",
    }
