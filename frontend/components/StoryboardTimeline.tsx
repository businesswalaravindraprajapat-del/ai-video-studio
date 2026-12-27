"use client";

import React, { useState } from "react";
import type { Project } from "./AutoPilotForm";

const ENGINES = [
  "veo",
  "dreamina",
  "kling",
  "hailuo",
  "wan22",
  "ltx25",
  "sora",
  "grok",
  "flux",
] as const;

export function StoryboardTimeline({ project }: { project: Project }) {
  const [engine, setEngine] = useState<(typeof ENGINES)[number]>("veo");

  return (
    <section className="rounded-xl border border-zinc-800 bg-zinc-900/70 p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold">{project.title}</h2>
          <p className="text-xs text-zinc-400">
            {project.scenes.length} shots • {project.aspect} • {project.style} •{" "}
            {project.grade}
          </p>
        </div>
        <div className="flex flex-wrap gap-1">
          {ENGINES.map((e) => (
            <button
              key={e}
              type="button"
              onClick={() => setEngine(e)}
              className={`text-xs px-2.5 py-1 rounded-full border ${
                engine === e
                  ? "bg-amber-500 text-zinc-950 border-amber-500 font-semibold"
                  : "bg-zinc-950 text-zinc-300 border-zinc-700"
              }`}
            >
              {e.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {project.scenes.map((shot) => (
          <article
            key={shot.id}
            className="rounded-lg border border-zinc-800 bg-zinc-950 p-3 space-y-1.5"
          >
            <div className="flex justify-between text-xs">
              <span className="font-semibold text-amber-400">
                #{shot.index} {shot.title}
              </span>
              <span className="text-zinc-400">
                {shot.duration}s • {shot.camera} • SFX: {shot.sfx}
              </span>
            </div>
            <p className="text-xs text-zinc-200">
              <strong>{shot.speaker_name}:</strong> {shot.dialogue}
            </p>
            <p className="text-xs text-zinc-400 font-mono break-words">
              {shot.prompts[engine] || shot.visual_prompt}
            </p>
          </article>
        ))}
      </div>
    </section>
  );
}
