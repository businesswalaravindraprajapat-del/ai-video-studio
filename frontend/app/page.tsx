"use client";

import React, { useState } from "react";
import { AutoPilotForm, type Project } from "../components/AutoPilotForm";
import { StoryboardTimeline } from "../components/StoryboardTimeline";
import { ProviderQueuePanel } from "../components/ProviderQueuePanel";
import { ExportPanel } from "../components/ExportPanel";

export default function HomePage() {
  const [project, setProject] = useState<Project | null>(null);

  return (
    <main className="max-w-6xl mx-auto px-4 py-6 space-y-5">
      <header className="space-y-1 border-b border-zinc-800 pb-4">
        <h1 className="text-2xl font-bold tracking-tight">
          AI Video Studio
        </h1>
        <p className="text-sm text-zinc-400">
          Hybrid Free-Tier Round-Robin Queue + Local Open-Source GPU (Wan 2.2,
          LTX-2.5, FLUX) + FFmpeg Stitching Pipeline.
        </p>
      </header>

      <AutoPilotForm onGenerated={setProject} />

      {project && (
        <>
          <StoryboardTimeline project={project} />
          <ProviderQueuePanel project={project} />
          <ExportPanel project={project} />
        </>
      )}
    </main>
  );
}
