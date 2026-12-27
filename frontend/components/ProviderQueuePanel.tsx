"use client";

import React, { useState } from "react";
import type { Project } from "./AutoPilotForm";

interface QueuedJob {
  job_id: string;
  shot: number;
  title: string;
  provider_name: string;
  tier: string;
  native_audio: boolean;
  status: string;
}

export function ProviderQueuePanel({ project }: { project: Project }) {
  const [preferLocal, setPreferLocal] = useState(false);
  const [requireAudio, setRequireAudio] = useState(false);
  const [jobs, setJobs] = useState<QueuedJob[]>([]);
  const [busy, setBusy] = useState(false);

  async function queueAll() {
    setBusy(true);
    try {
      const res = await fetch("/api/pipelines/video/queue", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          project_id: project.id,
          prefer_local: preferLocal,
          require_audio: requireAudio,
          scenes: project.scenes,
        }),
      });
      const data = await res.json();
      setJobs(data.jobs || []);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="rounded-xl border border-zinc-800 bg-zinc-900/70 p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold">
            Free-Tier Round-Robin Video Queue
          </h2>
          <p className="text-xs text-zinc-400">
            Rotates Veo 3.1, Dreamina, Kling, Hailuo, Runway &amp; fal.ai, then
            overflows to unlimited Wan 2.2 / LTX-2.5 / FFmpeg.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <label className="flex items-center gap-1">
            <input
              type="checkbox"
              checked={preferLocal}
              onChange={(e) => setPreferLocal(e.target.checked)}
            />
            Prefer Local GPU
          </label>
          <label className="flex items-center gap-1">
            <input
              type="checkbox"
              checked={requireAudio}
              onChange={(e) => setRequireAudio(e.target.checked)}
            />
            Native Audio Only
          </label>
          <button
            type="button"
            onClick={queueAll}
            disabled={busy}
            className="px-3 py-1.5 rounded-lg bg-sky-500 text-zinc-950 font-semibold"
          >
            {busy ? "Queuing..." : "Queue All Shots"}
          </button>
        </div>
      </div>

      {jobs.length > 0 && (
        <div className="space-y-1.5 max-h-60 overflow-y-auto">
          {jobs.map((j) => (
            <div
              key={j.job_id}
              className="flex flex-wrap justify-between items-center text-xs px-3 py-2 rounded-lg border border-zinc-800 bg-zinc-950"
            >
              <span>
                <strong>
                  #{j.shot} {j.title}
                </strong>{" "}
                → {j.provider_name}
                {j.native_audio ? " ♪" : ""}
              </span>
              <span className="px-2 py-0.5 rounded bg-zinc-800 text-zinc-200">
                {j.status}
              </span>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
