"use client";

import React, { useState } from "react";
import type { Project } from "./AutoPilotForm";

export function ExportPanel({ project }: { project: Project }) {
  const [resolution, setResolution] = useState("1080p");
  const [plan, setPlan] = useState<{
    stitch_command: string;
    srt: string;
    ffmpeg_installed: boolean;
  } | null>(null);

  async function buildPlan() {
    const res = await fetch("/api/pipelines/editor/plan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        aspect: project.aspect,
        resolution,
        grade: project.grade,
        scenes: project.scenes,
      }),
    });
    setPlan(await res.json());
  }

  return (
    <section className="rounded-xl border border-zinc-800 bg-zinc-900/70 p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold">
            FFmpeg Auto-Editor, Stitch &amp; SRT Subtitles
          </h2>
          <p className="text-xs text-zinc-400">
            Zero-watermark local MP4 assembly, color grade &amp; upscale commands.
          </p>
        </div>
        <div className="flex gap-2">
          <select
            value={resolution}
            onChange={(e) => setResolution(e.target.value)}
            className="text-xs rounded-lg border border-zinc-700 bg-zinc-950 px-2.5 py-1.5"
          >
            <option value="720p">720p</option>
            <option value="1080p">1080p</option>
            <option value="4k">4K</option>
          </select>
          <button
            type="button"
            onClick={buildPlan}
            className="text-xs px-3 py-1.5 rounded-lg bg-emerald-500 text-zinc-950 font-semibold"
          >
            Build FFmpeg Plan
          </button>
        </div>
      </div>

      {plan && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
          <pre className="p-3 rounded-lg border border-zinc-800 bg-zinc-950 overflow-x-auto whitespace-pre-wrap">
            {plan.stitch_command}
          </pre>
          <pre className="p-3 rounded-lg border border-zinc-800 bg-zinc-950 overflow-x-auto whitespace-pre-wrap max-h-52">
            {plan.srt}
          </pre>
        </div>
      )}
    </section>
  );
}
