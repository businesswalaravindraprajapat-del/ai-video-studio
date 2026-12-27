"use client";

import React, { useState } from "react";

export interface Shot {
  id: string;
  index: number;
  title: string;
  speaker_id: string;
  speaker_name: string;
  voice: string;
  dialogue: string;
  visual_prompt: string;
  style: string;
  camera: string;
  sfx: string;
  duration: number;
  seed: number;
  prompts: Record<string, string>;
}

export interface Project {
  id: string;
  title: string;
  topic: string;
  style: string;
  grade: string;
  lang: string;
  platform: string;
  mood: string;
  aspect: string;
  hook: string;
  loop: string;
  hashtags: string;
  scenes: Shot[];
}

export function AutoPilotForm({
  onGenerated,
}: {
  onGenerated: (project: Project) => void;
}) {
  const [topic, setTopic] = useState(
    "Rainy Rooftop Martial Arts Showdown: Arjun vs Rival Zero"
  );
  const [style, setStyle] = useState("action_fight");
  const [lang, setLang] = useState("hinglish");
  const [aspect, setAspect] = useState("9:16");
  const [sceneCount, setSceneCount] = useState(6);
  const [useGroq, setUseGroq] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await fetch("/api/pipelines/script", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          topic,
          style,
          lang,
          aspect,
          scene_count: sceneCount,
          use_groq: useGroq,
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      onGenerated(await res.json());
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Backend unreachable. Start FastAPI on port 8000."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="rounded-xl border border-zinc-800 bg-zinc-900/70 p-4 space-y-3"
    >
      <div className="flex items-center justify-between gap-2 flex-wrap">
        <h2 className="text-base font-semibold">
          Auto-Pilot Script &amp; Shot Pipeline
        </h2>
        <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
          Text → Script → Image → Video → Audio → FFmpeg
        </span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
        <input
          value={topic}
          onChange={(e) => setTopic(e.target.value)}
          placeholder="Describe your story, fighting scene, anime episode, or movie idea..."
          className="md:col-span-6 rounded-lg border border-zinc-700 bg-zinc-950 px-3 py-2 text-sm"
        />
        <select
          value={style}
          onChange={(e) => setStyle(e.target.value)}
          className="md:col-span-3 rounded-lg border border-zinc-700 bg-zinc-950 px-2.5 py-2 text-sm"
        >
          <option value="action_fight">Action / Fighting</option>
          <option value="movie_trailer">Movie Trailer</option>
          <option value="cinematic">Photorealistic Cinematic</option>
          <option value="anime">Anime / Shonen</option>
          <option value="cyberpunk">Cyberpunk Neon</option>
          <option value="pixar3d">3D Pixar / Unreal</option>
          <option value="mythology">Indian Mythology</option>
          <option value="horror">Horror / Thriller</option>
          <option value="documentary">Documentary</option>
          <option value="desi">Desi Drama</option>
        </select>
        <select
          value={lang}
          onChange={(e) => setLang(e.target.value)}
          className="md:col-span-3 rounded-lg border border-zinc-700 bg-zinc-950 px-2.5 py-2 text-sm"
        >
          <option value="hinglish">Hinglish</option>
          <option value="hindi">Hindi</option>
          <option value="english">English</option>
        </select>
        <select
          value={aspect}
          onChange={(e) => setAspect(e.target.value)}
          className="md:col-span-3 rounded-lg border border-zinc-700 bg-zinc-950 px-2.5 py-2 text-sm"
        >
          <option value="9:16">9:16 Reels / Shorts</option>
          <option value="16:9">16:9 YouTube / Movie</option>
          <option value="1:1">1:1 Square</option>
          <option value="4:5">4:5 Feed</option>
        </select>
        <input
          type="number"
          min={2}
          max={120}
          value={sceneCount}
          onChange={(e) => setSceneCount(Number(e.target.value))}
          className="md:col-span-2 rounded-lg border border-zinc-700 bg-zinc-950 px-2.5 py-2 text-sm"
        />
        <label className="md:col-span-3 flex items-center gap-2 text-xs text-zinc-300">
          <input
            type="checkbox"
            checked={useGroq}
            onChange={(e) => setUseGroq(e.target.checked)}
          />
          Enhance hook with Groq free LLM
        </label>
        <button
          type="submit"
          disabled={loading}
          className="md:col-span-4 rounded-lg bg-amber-500 text-zinc-950 font-semibold text-sm py-2 px-4 hover:bg-amber-400 disabled:opacity-50"
        >
          {loading ? "Generating..." : "Expand Script & Storyboard"}
        </button>
      </div>
      {error && <p className="text-xs text-red-400">{error}</p>}
    </form>
  );
}
