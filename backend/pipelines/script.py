"""
script.py — Script & Story Expansion Pipeline.
Turns a short prompt into a multi-character cast with locked Visual DNA,
shot-by-shot camera choreography (Photorealistic, Anime, Action/Fighting, Movie Trailer,
Mythology, Cyberpunk, 3D Pixar, Horror, Documentary, Desi Drama), and engine-specific prompts.
"""

from __future__ import annotations

import os
import random
import uuid
from typing import Dict, List, Optional


STYLE_PRESETS: Dict[str, Dict[str, str]] = {
    "cinematic": {
        "label": "Photorealistic Cinematic",
        "grade": "teal_orange",
        "tags": "35mm anamorphic lens, dramatic volumetric lighting, photorealistic, film grain, 8k",
    },
    "anime": {
        "label": "Anime / Shonen",
        "grade": "anime_vivid",
        "tags": "ufotable & Makoto Shinkai anime style, vibrant cel shading, glowing aura, dynamic impact frames",
    },
    "action_fight": {
        "label": "Action / Fighting Scenes",
        "grade": "teal_orange",
        "tags": "martial arts cinema, high-speed tracking shot, slow-motion impact dust, sparks, dramatic rim lighting",
    },
    "movie_trailer": {
        "label": "Hollywood Movie Trailer",
        "grade": "golden_epic",
        "tags": "IMAX blockbuster trailer, sweeping aerial drone shots, massive scale, intense lens flare",
    },
    "cyberpunk": {
        "label": "Cyberpunk Neon",
        "grade": "cyber_neon",
        "tags": "neon rain, wet asphalt reflections, holographic billboards, teal and magenta lighting",
    },
    "pixar3d": {
        "label": "3D Pixar / Unreal Engine",
        "grade": "anime_vivid",
        "tags": "3D animated film style, Unreal Engine 5, subsurface scattering, expressive eyes, warm rim light",
    },
    "mythology": {
        "label": "Epic Indian Mythology",
        "grade": "golden_epic",
        "tags": "grand epic Indian mythological cinema, divine golden aura, ancient temples, cosmic clouds, god rays",
    },
    "horror": {
        "label": "Dark Horror / Thriller",
        "grade": "horror_cold",
        "tags": "eerie horror cinematography, dense fog, flickering shadow light, desaturated teal-black tone",
    },
    "documentary": {
        "label": "Documentary / History",
        "grade": "noir_bw",
        "tags": "documentary film aesthetic, authentic textures, natural chiaroscuro lighting, sharp focus",
    },
    "desi": {
        "label": "Desi Drama / Story",
        "grade": "golden_epic",
        "tags": "warm Indian cinema aesthetic, colorful streets, authentic emotion, shallow depth of field",
    },
}


def build_characters(style: str, lang: str) -> List[Dict]:
    voice_lang = "en-US" if lang == "english" else "hi-IN"
    if style == "action_fight":
        return [
            {
                "id": "c1",
                "name": "Arjun (Striker)",
                "role": "Lead Fighter",
                "color": "#ef4444",
                "dna": "Athletic Indian martial artist in dark tactical jacket, wrapped fists, rain-soaked hair",
                "lang": voice_lang,
                "voice": "hi-IN-MadhurNeural" if voice_lang == "hi-IN" else "en-US-GuyNeural",
            },
            {
                "id": "c2",
                "name": "Rival Zero",
                "role": "Shadow Boss",
                "color": "#a855f7",
                "dna": "Armored hooded antagonist, glowing violet visor, dramatic flowing cloak",
                "lang": voice_lang,
                "voice": "hi-IN-MadhurNeural" if voice_lang == "hi-IN" else "en-US-ChristopherNeural",
            },
            {
                "id": "c3",
                "name": "Narrator",
                "role": "Trailer Voice",
                "color": "#f59e0b",
                "dna": "Deep epic movie trailer announcer",
                "lang": voice_lang,
                "voice": "hi-IN-SwaraNeural" if voice_lang == "hi-IN" else "en-US-AriaNeural",
            },
        ]
    return [
        {
            "id": "c1",
            "name": "Narrator",
            "role": "Viral Host",
            "color": "#f59e0b",
            "dna": "Crisp cinematic storytelling voiceover",
            "lang": voice_lang,
            "voice": "hi-IN-MadhurNeural" if voice_lang == "hi-IN" else "en-US-GuyNeural",
        },
        {
            "id": "c2",
            "name": "Aarav",
            "role": "Protagonist",
            "color": "#22d3ee",
            "dna": "28yo Indian lead, dark trench coat, sharp jawline, cinematic rim lighting",
            "lang": voice_lang,
            "voice": "hi-IN-MadhurNeural" if voice_lang == "hi-IN" else "en-US-ChristopherNeural",
        },
        {
            "id": "c3",
            "name": "Nova",
            "role": "AI Companion",
            "color": "#e879f9",
            "dna": "Holographic glowing AI companion with cyan-magenta aura, serene expressive face",
            "lang": voice_lang,
            "voice": "hi-IN-SwaraNeural" if voice_lang == "hi-IN" else "en-US-AriaNeural",
        },
    ]


def build_engine_prompts(shot: Dict, style_key: str, aspect: str, mood: str) -> Dict[str, str]:
    style = STYLE_PRESETS.get(style_key, STYLE_PRESETS["cinematic"])
    base = f"{shot['visual_prompt']}. Style: {style['tags']}."
    dur = min(10, max(4, round(float(shot.get("duration", 5)))))
    cam = shot.get("camera", "zoom-in")
    return {
        "veo": f"[Google Flow / Veo 3.1] {base} Audio: {shot['speaker_name']} says \"{shot['dialogue']}\" + {shot['sfx']} SFX + {mood} music. Aspect {aspect}.",
        "dreamina": f"[Dreamina Seedance 2.5] {base} Synced dialogue & SFX, camera {cam}, {aspect}, {dur}s.",
        "kling": f"{base} Camera: {cam}. Realistic physics, smooth 24fps, {aspect}, --duration {dur}s",
        "hailuo": f"[Hailuo MiniMax] Natural physics: {base} Camera {cam}.",
        "wan22": f"Wan2.2 T2V/I2V: {base} Smooth motion, 24fps, seed {shot['seed']}.",
        "ltx25": f"LTX-2.5 audio+multishot: {base} Dialogue: \"{shot['dialogue']}\" SFX: {shot['sfx']}.",
        "sora": f"[OpenAI Sora] {shot['title']} | {aspect} | {dur}s. {base}",
        "grok": f"[xAI Grok] Ultra-vivid {style_key} frame: {shot['visual_prompt']}, {aspect}.",
        "flux": f"{shot['visual_prompt']}, {style['tags']} --ar {aspect} --seed {shot['seed']}",
    }


async def expand_with_groq_optional(topic: str, style: str, lang: str, scene_count: int) -> Optional[str]:
    """Optional free-tier Groq LLM enhancement when GROQ_API_KEY is configured."""
    key = os.getenv("GROQ_API_KEY", "").strip()
    if not key:
        return None
    prompt = (
        f"Write a punchy 1-sentence viral 3-second hook in {lang} for a {style} video about: {topic}. "
        f"Plan is {scene_count} shots. Reply with ONLY the hook sentence."
    )
    try:
        import httpx
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {key}"},
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7,
                },
            )
            if r.status_code == 200:
                return r.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return None
    return None


def expand_script(
    topic: str,
    style: str = "cinematic",
    lang: str = "hinglish",
    platform: str = "Instagram Reels",
    mood: str = "epic",
    aspect: str = "9:16",
    scene_count: int = 6,
    custom_hook: Optional[str] = None,
) -> Dict:
    style_key = style if style in STYLE_PRESETS else "cinematic"
    count = max(2, min(120, int(scene_count)))
    chars = build_characters(style_key, lang)
    cameras = ["shake", "pan-right", "zoom-in", "shake", "pan-left", "zoom-out"] if style_key == "action_fight" else ["zoom-in", "pan-right", "zoom-out", "pan-left", "shake", "glitch"]
    sfxs = ["boom", "whoosh", "riser", "thunder", "glitch", "boom"]

    shots_meta = (
        [
            "Rainy rooftop stare-down, low angle, tension rising",
            "Explosive whip-pan kick clash, sparks and shockwave dust",
            "Slow-motion mid-air block, glowing energy impact flash",
            "Rapid handheld close-quarters combo, breath vapor",
            "Knockback skid across wet concrete, fierce expression",
            "Climactic final strike silhouette against lightning sky",
        ]
        if style_key == "action_fight"
        else [
            "Extreme close-up eye reveal hook shot",
            "Sweeping wide aerial establishing shot",
            "Low-angle heroic tracking shot with volumetric rays",
            "Over-the-shoulder tension reveal with floating dust",
            "Dynamic high-energy action shot with glowing trails",
            "Iconic cliffhanger silhouette against massive sky",
        ]
    )

    lines = (
        [
            f'रुकिए! "{topic}" का वो सीन जो किसी ने नहीं देखा...',
            "अचानक हवा थम गई और सामने से खतरा बढ़ा।",
            "अब आर या पार की जंग शुरू हो चुकी थी!",
            "तभी एक ऐसा मोड़ आया जिसने सब बदल दिया!",
            "आखिरी धमाके ने पूरे आसमान को हिला दिया!",
            'पार्ट 2 चाहिए? कमेंट में लिखो "NEXT"!',
        ]
        if lang == "hindi"
        else [
            f'Stop scrolling! Nobody expected what happens next in "{topic}"...',
            "Suddenly the horizon cracked open with lightning.",
            "There was no turning back — one move decides everything.",
            "Then came the twist that flipped the entire story.",
            "With zero seconds left, the climax erupted!",
            'Want Part 2? Comment "NEXT" and follow!',
        ]
        if lang == "english"
        else [
            f'Ruko! "{topic}" ka woh scene jo kisi ne pehle nahi dekha...',
            "Achanak puri duniya ruk gayi — samne se khatra aaya!",
            "Ab faisle ka waqt hai — ek galti aur sab khatam!",
            "Tabhi ek hidden twist ne pura khel palat diya!",
            "Bijli chamki, music drop hua, aur climax ne hila diya!",
            'Part 2 chahiye? Comment mein "NEXT" likho aur follow karo!',
        ]
    )

    scenes: List[Dict] = []
    for i in range(count):
        is_first, is_last = i == 0, i == count - 1
        beat = 0 if is_first else (5 if is_last else 1 + ((i - 1) % 4))
        speaker = chars[i % len(chars)]
        dialogue = custom_hook if (is_first and custom_hook) else lines[beat]
        shot = {
            "id": f"shot_{uuid.uuid4().hex[:8]}",
            "index": i + 1,
            "title": "HOOK (0-3s)" if is_first else ("VIRAL LOOP / CTA" if is_last else f"SHOT {i + 1}"),
            "speaker_id": speaker["id"],
            "speaker_name": speaker["name"],
            "voice": speaker["voice"],
            "dialogue": dialogue,
            "visual_prompt": f"{shots_meta[beat]}, {topic}, featuring {speaker['name']} ({speaker['dna']})",
            "style": style_key,
            "camera": cameras[i % len(cameras)],
            "sfx": "boom" if is_first else ("riser" if is_last else sfxs[i % len(sfxs)]),
            "duration": 4.5 if (is_first or is_last) else 5.0,
            "seed": random.randint(1000, 999999),
        }
        shot["prompts"] = build_engine_prompts(shot, style_key, aspect, mood)
        scenes.append(shot)

    return {
        "id": f"proj_{uuid.uuid4().hex[:8]}",
        "title": topic[:80],
        "topic": topic,
        "style": style_key,
        "grade": STYLE_PRESETS[style_key]["grade"],
        "lang": lang,
        "platform": platform,
        "mood": mood,
        "aspect": aspect,
        "hook": scenes[0]["dialogue"],
        "loop": scenes[-1]["dialogue"],
        "hashtags": f"#AIvideo #ViralReels #Shorts #{style_key} #Veo3 #Dreamina #KlingAI #Wan22 #LTX25",
        "characters": chars,
        "scenes": scenes,
    }
