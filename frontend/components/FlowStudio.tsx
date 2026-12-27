"use client";

import React, { useEffect, useState } from "react";

type ViewId = "create" | "scenebuilder" | "elements" | "downloader" | "models";
type GenMode = "text_to_video" | "frames_to_video" | "ingredients_to_video" | "extend";

interface StudioAsset {
  id: string;
  filename: string;
  video_url: string;
  thumb_url?: string | null;
  duration: number;
  size_bytes: number;
  frame_source?: string;
  voice_provider?: string;
  prompt?: string;
  dialogue?: string;
  speaker_name?: string;
  style?: string;
  aspect?: string;
  camera?: string;
  grade?: string;
  kind?: string;
  title?: string;
  clip_count?: number;
}

interface StudioElement {
  id: string;
  name: string;
  role: string;
  dna: string;
  voice: string;
  color: string;
  image_url?: string | null;
  image_filename?: string | null;
}

interface ProviderRow {
  id: string;
  name: string;
  tier: string;
  free_allowance: string;
  remaining: number | null;
  daily_limit: number;
  reset_period: string;
  native_audio: boolean;
  strength: string;
  catch: string;
}

const VOICES = [
  { id: "hi-IN-SwaraNeural", label: "Swara (Hindi/Hinglish Female)" },
  { id: "hi-IN-MadhurNeural", label: "Madhur (Hindi/Hinglish Male)" },
  { id: "en-IN-NeerjaNeural", label: "Neerja (Indian EN Female)" },
  { id: "en-IN-PrabhatNeural", label: "Prabhat (Indian EN Male)" },
  { id: "en-US-AriaNeural", label: "Aria (Global EN Female)" },
  { id: "en-US-GuyNeural", label: "Guy (Global EN Male)" },
];

const MODELS = [
  { id: "local_studio_mp4", label: "FlowForge Local MP4 (Free ∞)" },
  { id: "local_wan22", label: "Wan 2.2 • ComfyUI (Apache 2.0)" },
  { id: "local_ltx25", label: "LTX-2.5 • Audio + Multi-shot" },
  { id: "google_flow_veo", label: "Google Flow / Veo 3.1 (50/day)" },
  { id: "dreamina_seedance", label: "Dreamina Seedance 2.5 (120/day)" },
  { id: "kling_ai", label: "Kling AI 2.x (Daily Free)" },
  { id: "hailuo_minimax", label: "Hailuo MiniMax (Natural Physics)" },
];

const CAMERAS = [
  { id: "zoom-in", label: "Dolly In" },
  { id: "zoom-out", label: "Pull Back" },
  { id: "pan-right", label: "Pan Right" },
  { id: "pan-left", label: "Pan Left" },
  { id: "shake", label: "Action Shake" },
];

const STYLES = [
  { id: "action_fight", label: "Action / Fight" },
  { id: "movie_trailer", label: "Movie Trailer" },
  { id: "cinematic", label: "Photorealistic" },
  { id: "cyberpunk", label: "Cyberpunk Neon" },
  { id: "anime", label: "Anime / Shonen" },
  { id: "mythology", label: "Mythology Epic" },
  { id: "pixar3d", label: "3D Pixar" },
  { id: "horror", label: "Horror" },
];

const GRADES = [
  { id: "teal_orange", label: "Teal & Orange" },
  { id: "golden_epic", label: "Golden Epic" },
  { id: "cyber_neon", label: "Cyber Neon" },
  { id: "anime_vivid", label: "Anime Vivid" },
  { id: "horror_cold", label: "Horror Cold" },
  { id: "noir_bw", label: "Noir B&W" },
  { id: "none", label: "Natural" },
];

export function FlowStudio() {
  const [view, setView] = useState<ViewId>("create");
  const [mode, setMode] = useState<GenMode>("text_to_video");
  const [assets, setAssets] = useState<StudioAsset[]>([]);
  const [elements, setElements] = useState<StudioElement[]>([]);
  const [providers, setProviders] = useState<ProviderRow[]>([]);
  const [activeAsset, setActiveAsset] = useState<StudioAsset | null>(null);
  const [sequence, setSequence] = useState<StudioAsset[]>([]);
  const [healthInfo, setHealthInfo] = useState<{ ffmpeg: boolean; ytdlp: boolean; comfy: string }>({
    ffmpeg: false,
    ytdlp: false,
    comfy: "",
  });

  // Reel Downloader state
  const [reelUrl, setReelUrl] = useState("");
  const [reelQuality, setReelQuality] = useState("1080p");
  const [reelBusy, setReelBusy] = useState(false);
  const [reelCmd, setReelCmd] = useState("");
  const [reelErr, setReelErr] = useState("");

  // Director Dock state
  const [prompt, setPrompt] = useState(
    "Rainy cyberpunk Mumbai rooftop, neon reflections, dramatic warrior stare-down, 35mm anamorphic lens"
  );
  const [dialogue, setDialogue] = useState(
    "Ruko! Mumbai ki is baarish mein ek aisi jung shuru hone wali hai jo sab badal degi."
  );
  const [speakerName, setSpeakerName] = useState("Narrator");
  const [voice, setVoice] = useState("hi-IN-SwaraNeural");
  const [model, setModel] = useState("local_studio_mp4");
  const [style, setStyle] = useState("action_fight");
  const [aspect, setAspect] = useState("9:16");
  const [camera, setCamera] = useState("zoom-in");
  const [grade, setGrade] = useState("teal_orange");
  const [duration, setDuration] = useState(5);
  const [useAudioBed, setUseAudioBed] = useState(true);
  const [burnCaptions, setBurnCaptions] = useState(true);
  const [selectedFrameUrl, setSelectedFrameUrl] = useState<string | null>(null);
  const [selectedFrameFile, setSelectedFrameFile] = useState<string | null>(null);
  const [selectedElement, setSelectedElement] = useState<StudioElement | null>(null);

  // Elements form
  const [elName, setElName] = useState("");
  const [elRole, setElRole] = useState("Lead Fighter");
  const [elDna, setElDna] = useState("");
  const [elVoice, setElVoice] = useState("hi-IN-MadhurNeural");
  const [elImgFile, setElImgFile] = useState<string | null>(null);

  // Status
  const [generating, setGenerating] = useState(false);
  const [stitching, setStitching] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  function showToast(msg: string) {
    setToast(msg);
    setTimeout(() => setToast((cur) => (cur === msg ? null : cur)), 3200);
  }

  async function refreshData() {
    try {
      const [hRes, aRes, pRes] = await Promise.all([
        fetch("/api/health"),
        fetch("/api/studio/assets"),
        fetch("/api/providers"),
      ]);
      if (hRes.ok) {
        const h = await hRes.json();
        setHealthInfo({ ffmpeg: !!h.ffmpeg_installed, ytdlp: !!h.ytdlp_installed, comfy: h.comfyui_url || "" });
      }
      if (aRes.ok) {
        const a = await aRes.json();
        const list: StudioAsset[] = a.assets || [];
        setAssets(list);
        setElements(a.elements || []);
        if (list.length > 0) {
          setActiveAsset((cur) => cur || list[0]);
          setSequence((cur) => (cur.length ? cur : list.filter((x) => x.kind !== "movie").slice(0, 4)));
        }
      }
      if (pRes.ok) {
        const p = await pRes.json();
        setProviders(p.video || []);
      }
    } catch {
      showToast("Backend API unreachable on /api — start FastAPI server.");
    }
  }

  useEffect(() => {
    refreshData();
  }, []);

  async function handleFileToDataUrl(file: File): Promise<string> {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result));
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });
  }

  async function onUploadStartFrame(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    const dataUrl = await handleFileToDataUrl(file);
    const res = await fetch("/api/studio/upload-frame", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: file.name, data_url: dataUrl }),
    });
    const d = await res.json();
    if (d.ok) {
      setSelectedFrameUrl(d.url);
      setSelectedFrameFile(d.filename);
      setMode("frames_to_video");
      showToast(`Start frame loaded: ${file.name}`);
    }
    e.target.value = "";
  }

  async function onUploadElementImage(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    const dataUrl = await handleFileToDataUrl(file);
    const res = await fetch("/api/studio/upload-frame", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ filename: file.name, data_url: dataUrl }),
    });
    const d = await res.json();
    if (d.ok) {
      setElImgFile(d.filename);
      showToast(`Ingredient image ready: ${file.name}`);
    }
    e.target.value = "";
  }

  async function handleGenerateShot(e: React.FormEvent) {
    e.preventDefault();
    if (!prompt.trim() || generating) return;
    setGenerating(true);
    try {
      const fullPrompt =
        selectedElement && mode === "ingredients_to_video"
          ? `${prompt} | Character Ingredient: ${selectedElement.name} (${selectedElement.dna})`
          : prompt;
      const frameFile =
        mode === "frames_to_video"
          ? selectedFrameFile
          : mode === "ingredients_to_video"
          ? selectedElement?.image_filename || null
          : null;

      const res = await fetch("/api/studio/generate-shot", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          prompt: fullPrompt,
          mode,
          model,
          style,
          aspect,
          camera,
          grade,
          duration,
          dialogue,
          voice,
          speaker_name: speakerName,
          frame_filename: frameFile,
          use_audio_bed: useAudioBed,
          burn_captions: burnCaptions,
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      const created: StudioAsset = await res.json();
      setAssets((prev) => [created, ...prev]);
      setActiveAsset(created);
      setSequence((prev) => [...prev, created]);
      setView("create");
      showToast(`Shot rendered (${created.duration}s MP4 • ${created.voice_provider})`);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Render failed");
    } finally {
      setGenerating(false);
    }
  }

  async function handleStitchMovie() {
    if (!sequence.length || stitching) return;
    setStitching(true);
    try {
      const res = await fetch("/api/studio/stitch", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          filenames: sequence.map((s) => s.filename),
          aspect,
          title: `Scenebuilder Movie (${sequence.length} shots)`,
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      const movie: StudioAsset = await res.json();
      setAssets((prev) => [movie, ...prev]);
      setActiveAsset(movie);
      setView("create");
      showToast(`Stitched ${movie.clip_count} shots -> ${movie.duration}s MP4!`);
    } catch (err) {
      showToast(err instanceof Error ? err.message : "Stitch failed");
    } finally {
      setStitching(false);
    }
  }

  async function handleAddElement(e: React.FormEvent) {
    e.preventDefault();
    if (!elName.trim() || !elDna.trim()) return;
    const res = await fetch("/api/studio/elements", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: elName,
        role: elRole,
        dna: elDna,
        voice: elVoice,
        color: "#f59e0b",
        image_filename: elImgFile,
      }),
    });
    const d = await res.json();
    if (d.ok) {
      setElements(d.elements);
      setElName("");
      setElDna("");
      setElImgFile(null);
      showToast("Saved Element / Ingredient!");
    }
  }

  async function handlePreviewYtdlpCmd() {
    setReelErr("");
    setReelCmd("");
    try {
      const res = await fetch("/api/studio/download-reel/plan", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: reelUrl, quality: reelQuality }),
      });
      const d = await res.json();
      if (!res.ok) throw new Error(d.detail || "Invalid URL");
      setReelCmd(d.command);
      showToast(`${d.platform} command ready!`);
    } catch (err) {
      setReelErr(err instanceof Error ? err.message : "Could not generate command.");
    }
  }

  async function handleDownloadReel(e: React.FormEvent) {
    e.preventDefault();
    if (!reelUrl.trim() || reelBusy) return;
    setReelBusy(true);
    setReelErr("");
    try {
      const res = await fetch("/api/studio/download-reel", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: reelUrl, quality: reelQuality }),
      });
      const d = await res.json();
      if (!res.ok) throw new Error(d.detail || "Download failed");
      setAssets((prev) => [d, ...prev]);
      if (d.kind !== "audio") setActiveAsset(d);
      setReelUrl("");
      showToast(`Downloaded ${d.platform} ${d.kind === "audio" ? "MP3" : "MP4"} (${d.duration}s)!`);
    } catch (err) {
      setReelErr(err instanceof Error ? err.message : "Download failed.");
    } finally {
      setReelBusy(false);
    }
  }

  function moveSeq(idx: number, dir: -1 | 1) {
    const next = [...sequence];
    const target = idx + dir;
    if (target < 0 || target >= next.length) return;
    [next[idx], next[target]] = [next[target], next[idx]];
    setSequence(next);
  }

  const totalSeqSec = sequence.reduce((a, b) => a + (b.duration || 0), 0);

  return (
    <div className="min-h-screen flex bg-[#07080b] text-zinc-100">
      {/* Left Slim Rail (Kling AI / Google Flow Navigation) */}
      <aside className="w-16 sm:w-52 shrink-0 border-r border-white/10 bg-[#0b0c11] flex flex-col justify-between p-2 sm:p-3">
        <div className="space-y-4">
          <div className="flex items-center gap-2.5 px-1 py-1">
            <div className="w-9 h-9 rounded-xl glow-btn flex items-center justify-center font-black text-zinc-950 text-sm shrink-0">
              FF
            </div>
            <div className="hidden sm:block min-w-0">
              <div className="font-bold text-sm tracking-tight truncate">FlowForge AI</div>
              <div className="text-[11px] text-zinc-400 truncate">Kling × Flow Studio</div>
            </div>
          </div>

          <nav className="space-y-1">
            {([
              ["create", "✦", "Create Studio"],
              ["scenebuilder", "▤", `Scenebuilder (${sequence.length})`],
              ["elements", "◈", `Ingredients (${elements.length})`],
              ["downloader", "↓", "Reel Downloader"],
              ["models", "⇄", "Models & Queue"],
            ] as const).map(([id, icon, label]) => (
              <button
                key={id}
                type="button"
                onClick={() => setView(id)}
                className={`w-full flex items-center gap-2.5 px-2.5 py-2.5 rounded-xl text-xs font-medium transition cursor-pointer ${
                  view === id
                    ? "bg-white/10 text-white border border-white/15"
                    : "text-zinc-400 hover:bg-white/5 hover:text-zinc-100 border border-transparent"
                }`}
              >
                <span className="text-base leading-none w-5 text-center">{icon}</span>
                <span className="hidden sm:inline truncate">{label}</span>
              </button>
            ))}
          </nav>
        </div>

        <div className="hidden sm:block rounded-xl border border-white/10 bg-white/[0.03] p-2.5 text-[11px] space-y-1">
          <div className="flex items-center gap-1.5 font-semibold text-emerald-400">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
            {healthInfo.ffmpeg ? "FFmpeg MP4 Live" : "Checking Engine"}
          </div>
          <p className="text-zinc-400 leading-snug">
            Local MP4 renders are free, unlimited &amp; zero-watermark.
          </p>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 min-w-0 flex flex-col">
        {/* Top Bar */}
        <header className="h-14 border-b border-white/10 bg-[#0b0c11]/80 backdrop-blur px-4 flex items-center justify-between gap-2 shrink-0">
          <div className="flex items-center gap-2 min-w-0">
            <span className="text-sm font-semibold truncate">
              {view === "create"
                ? "Cinema Generation Stage"
                : view === "scenebuilder"
                ? "Flow Scenebuilder Timeline"
                : view === "elements"
                ? "Locked Character Ingredients"
                : view === "downloader"
                ? "IG / YT / FB Reel Downloader"
                : "2026 Models & Free-Tier Queue"}
            </span>
            <span className="hidden md:inline-block text-[11px] px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-300 border border-amber-500/30">
              {aspect} • {duration}s • Edge-TTS
            </span>
          </div>

          <div className="flex items-center gap-2">
            {activeAsset && (
              <a
                href={activeAsset.video_url}
                download={activeAsset.filename}
                className="text-xs px-3 py-1.5 rounded-lg border border-white/15 bg-white/5 hover:bg-white/10 font-medium"
              >
                ⬇ Download MP4
              </a>
            )}
            <button
              type="button"
              onClick={handleStitchMovie}
              disabled={!sequence.length || stitching}
              className="text-xs px-3 py-1.5 rounded-lg bg-white text-zinc-950 font-semibold hover:bg-zinc-200 disabled:opacity-40 cursor-pointer"
            >
              {stitching ? "Stitching..." : `Export Movie (${totalSeqSec.toFixed(0)}s)`}
            </button>
          </div>
        </header>

        {/* Views */}
        <main className="flex-1 overflow-y-auto p-4 pb-52 max-w-6xl w-full mx-auto space-y-4">
          {view === "create" && (
            <>
              {/* Hero Cinema Monitor */}
              <div className="rounded-2xl border border-white/10 bg-[#0d0f15] overflow-hidden">
                <div className="relative bg-black flex items-center justify-center min-h-[360px] max-h-[500px] p-2">
                  {activeAsset ? (
                    <video
                      key={activeAsset.video_url}
                      src={activeAsset.video_url}
                      controls
                      autoPlay
                      loop
                      playsInline
                      className="max-h-[470px] w-auto max-w-full rounded-xl shadow-2xl"
                    />
                  ) : (
                    <div className="text-center space-y-2 py-20 text-zinc-500">
                      <div className="text-3xl">🎬</div>
                      <p className="text-sm">Write a prompt below and click Generate to render a real MP4 shot.</p>
                    </div>
                  )}
                </div>

                {activeAsset && (
                  <div className="px-4 py-3 border-t border-white/10 flex flex-wrap items-center justify-between gap-2 text-xs">
                    <div className="min-w-0 space-y-0.5">
                      <div className="font-semibold truncate max-w-xl">
                        {activeAsset.title || activeAsset.prompt || activeAsset.filename}
                      </div>
                      <div className="text-zinc-400">
                        {activeAsset.duration}s • {(activeAsset.size_bytes / 1048576).toFixed(2)} MB
                        {activeAsset.frame_source ? ` • Frame: ${activeAsset.frame_source}` : ""}
                        {activeAsset.voice_provider && activeAsset.voice_provider !== "none"
                          ? ` • Voice: ${activeAsset.voice_provider}`
                          : ""}
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => {
                          setSequence((prev) => [...prev, activeAsset]);
                          showToast("Added shot to Scenebuilder timeline!");
                        }}
                        className="px-2.5 py-1 rounded-lg border border-white/15 bg-white/5 hover:bg-white/10 cursor-pointer"
                      >
                        + Add to Scene
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          setMode("extend");
                          setPrompt(`Continue seamlessly from previous shot: ${activeAsset.prompt || ""}`);
                          showToast("Extend mode ready — tweak prompt & hit Generate!");
                        }}
                        className="px-2.5 py-1 rounded-lg border border-amber-500/40 bg-amber-500/10 text-amber-300 cursor-pointer"
                      >
                        ↻ Extend Shot
                      </button>
                    </div>
                  </div>
                )}
              </div>

              {/* Generated Asset Filmstrip */}
              <div className="space-y-2">
                <div className="flex items-center justify-between text-xs text-zinc-400">
                  <span>Rendered Shots &amp; Movies ({assets.length})</span>
                  <span>Click any clip to preview</span>
                </div>
                <div className="flex gap-3 overflow-x-auto pb-2">
                  {assets.map((a) => (
                    <button
                      key={a.id}
                      type="button"
                      onClick={() => setActiveAsset(a)}
                      className={`w-36 shrink-0 rounded-xl overflow-hidden border text-left transition cursor-pointer ${
                        activeAsset?.id === a.id
                          ? "border-amber-400 ring-2 ring-amber-500/30"
                          : "border-white/10 hover:border-white/30"
                      } bg-[#11131a]`}
                    >
                      <div className="h-24 bg-zinc-900 overflow-hidden relative flex items-center justify-center">
                        {a.thumb_url ? (
                          <img src={a.thumb_url} alt={a.filename} className="w-full h-full object-cover" />
                        ) : (
                          <span className="text-xl">{a.kind === "movie" ? "🎞" : "🎥"}</span>
                        )}
                        <span className="absolute bottom-1 right-1 text-[10px] px-1.5 py-0.5 rounded bg-black/75 text-white">
                          {a.duration}s
                        </span>
                      </div>
                      <div className="p-2 text-[11px] truncate text-zinc-300">
                        {a.kind === "movie" ? `🎬 ${a.title}` : a.dialogue || a.prompt || a.filename}
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            </>
          )}

          {view === "scenebuilder" && (
            <div className="rounded-2xl border border-white/10 bg-[#0d0f15] p-4 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-base font-semibold">Flow Scenebuilder Timeline</h2>
                  <p className="text-xs text-zinc-400">
                    Reorder unlimited shots and stitch them into one seamless H.264/AAC movie MP4.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={handleStitchMovie}
                  disabled={!sequence.length || stitching}
                  className="text-xs px-4 py-2 rounded-xl glow-btn text-zinc-950 font-bold disabled:opacity-40 cursor-pointer"
                >
                  {stitching ? "Stitching MP4…" : `Stitch ${sequence.length} Shots (${totalSeqSec.toFixed(1)}s)`}
                </button>
              </div>
              <div className="space-y-2">
                {sequence.map((s, idx) => (
                  <div
                    key={`${s.id}_${idx}`}
                    className="flex items-center gap-3 p-2.5 rounded-xl border border-white/10 bg-white/[0.03]"
                  >
                    <span className="text-xs font-mono text-amber-400 w-7">#{idx + 1}</span>
                    {s.thumb_url && (
                      <img src={s.thumb_url} alt="" className="w-10 h-14 object-cover rounded-lg shrink-0" />
                    )}
                    <div className="flex-1 min-w-0 text-xs">
                      <div className="font-semibold truncate">{s.dialogue || s.prompt || s.filename}</div>
                      <div className="text-zinc-400">
                        {s.duration}s • {s.camera || "motion"} • {s.style || "cinema"}
                      </div>
                    </div>
                    <div className="flex gap-1">
                      <button type="button" onClick={() => moveSeq(idx, -1)} className="px-2 py-1 rounded bg-white/5 hover:bg-white/10 text-xs cursor-pointer">↑</button>
                      <button type="button" onClick={() => moveSeq(idx, 1)} className="px-2 py-1 rounded bg-white/5 hover:bg-white/10 text-xs cursor-pointer">↓</button>
                      <button type="button" onClick={() => setSequence((p) => p.filter((_, i) => i !== idx))} className="px-2 py-1 rounded bg-white/5 hover:bg-red-500/20 text-red-400 text-xs cursor-pointer">✕</button>
                    </div>
                  </div>
                ))}
                {!sequence.length && <p className="text-xs text-zinc-500">Add shots from Create Studio to build your movie.</p>}
              </div>
            </div>
          )}

          {view === "elements" && (
            <div className="space-y-4">
              <form onSubmit={handleAddElement} className="rounded-2xl border border-white/10 bg-[#0d0f15] p-4 space-y-3">
                <h2 className="text-base font-semibold">Add Locked Character / Prop Ingredient</h2>
                <div className="grid grid-cols-1 md:grid-cols-12 gap-2.5 text-xs">
                  <input value={elName} onChange={(e) => setElName(e.target.value)} placeholder="Name (e.g. Arjun)" className="md:col-span-3 px-3 py-2 rounded-lg bg-zinc-950 border border-white/10" />
                  <input value={elRole} onChange={(e) => setElRole(e.target.value)} placeholder="Role (Hero/Boss)" className="md:col-span-3 px-3 py-2 rounded-lg bg-zinc-950 border border-white/10" />
                  <select value={elVoice} onChange={(e) => setElVoice(e.target.value)} className="md:col-span-3 px-2.5 py-2 rounded-lg bg-zinc-950 border border-white/10">
                    {VOICES.map((v) => <option key={v.id} value={v.id}>{v.label}</option>)}
                  </select>
                  <label className="md:col-span-3 flex items-center justify-center rounded-lg border border-dashed border-white/20 bg-zinc-950 cursor-pointer hover:border-amber-400">
                    <span>{elImgFile ? `✓ ${elImgFile}` : "Upload Portrait"}</span>
                    <input type="file" accept="image/*" onChange={onUploadElementImage} className="hidden" />
                  </label>
                  <input value={elDna} onChange={(e) => setElDna(e.target.value)} placeholder="Locked Visual DNA (face, hair, outfit, armor, lighting)..." className="md:col-span-9 px-3 py-2 rounded-lg bg-zinc-950 border border-white/10" />
                  <button type="submit" className="md:col-span-3 rounded-lg bg-amber-500 text-zinc-950 font-semibold py-2 cursor-pointer">Save Ingredient</button>
                </div>
              </form>

              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                {elements.map((el) => (
                  <div key={el.id} className="rounded-2xl border border-white/10 bg-[#0d0f15] p-3 flex gap-3 items-start">
                    <div className="w-16 h-20 rounded-xl bg-zinc-900 overflow-hidden shrink-0 flex items-center justify-center text-2xl">
                      {el.image_url ? <img src={el.image_url} alt={el.name} className="w-full h-full object-cover" /> : "🎭"}
                    </div>
                    <div className="flex-1 min-w-0 text-xs space-y-1">
                      <div className="font-semibold">{el.name}</div>
                      <div className="text-zinc-400">{el.role} • {el.voice}</div>
                      <p className="text-zinc-500 line-clamp-2">{el.dna}</p>
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedElement(el);
                          setVoice(el.voice);
                          setSpeakerName(el.name);
                          setMode("ingredients_to_video");
                          setView("create");
                          showToast(`Active ingredient: ${el.name}`);
                        }}
                        className="mt-1 px-2.5 py-1 rounded-lg bg-amber-500/15 text-amber-300 border border-amber-500/30 cursor-pointer"
                      >
                        Use in Prompt
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {view === "models" && (
            <div className="rounded-2xl border border-white/10 bg-[#0d0f15] p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-base font-semibold">2026 Free-Tier Round-Robin Video Pool &amp; Local GPU</h2>
                  <p className="text-xs text-zinc-400">Cloud free tiers rotate automatically; local FFmpeg &amp; ComfyUI (Wan 2.2 / LTX-2.5) have zero limits.</p>
                </div>
                <button
                  type="button"
                  onClick={async () => {
                    await fetch("/api/providers/reset-daily", { method: "POST" });
                    refreshData();
                    showToast("Reset daily quotas!");
                  }}
                  className="text-xs px-3 py-1.5 rounded-lg border border-white/15 bg-white/5 cursor-pointer"
                >
                  Reset Daily Credits
                </button>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-xs border-collapse min-w-[640px]">
                  <thead>
                    <tr className="border-b border-white/10 text-left text-zinc-400">
                      <th className="py-2 pr-3">Model / Engine</th>
                      <th className="py-2 pr-3">Allowance</th>
                      <th className="py-2 pr-3">Strength</th>
                      <th className="py-2 pr-3">Catch</th>
                      <th className="py-2 text-right">Remaining</th>
                    </tr>
                  </thead>
                  <tbody>
                    {providers.map((p) => (
                      <tr key={p.id} className="border-b border-white/5">
                        <td className="py-2 pr-3 font-medium">{p.name}{p.native_audio ? " ♪" : ""}</td>
                        <td className="py-2 pr-3 text-zinc-400">{p.free_allowance}</td>
                        <td className="py-2 pr-3">{p.strength}</td>
                        <td className="py-2 pr-3 text-zinc-400">{p.catch}</td>
                        <td className="py-2 text-right font-mono text-emerald-400">
                          {p.remaining === null ? "∞ Local" : `${p.remaining}/${p.daily_limit}`}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {view === "downloader" && (
            <div className="space-y-4">
              <form
                onSubmit={handleDownloadReel}
                className="rounded-2xl border border-white/10 bg-[#0d0f15] p-4 space-y-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-base font-semibold">Reels &amp; Shorts Link Downloader</h2>
                    <p className="text-xs text-zinc-400">
                      Paste a public Instagram Reel, YouTube Short/video, or Facebook Reel URL to save via yt-dlp directly into your library &amp; Scenebuilder.
                    </p>
                  </div>
                  <span className="text-[11px] px-2.5 py-0.5 rounded-full border border-emerald-500/30 bg-emerald-500/10 text-emerald-300">
                    {healthInfo.ytdlp ? "yt-dlp Ready" : "CLI Mode"}
                  </span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-12 gap-2.5 text-xs">
                  <input
                    value={reelUrl}
                    onChange={(e) => setReelUrl(e.target.value)}
                    placeholder="https://www.instagram.com/reel/...  or  https://youtube.com/shorts/...  or  https://fb.watch/..."
                    className="md:col-span-7 px-3 py-2.5 rounded-xl bg-zinc-950 border border-white/10 focus:outline-none focus:border-amber-400"
                  />
                  <select
                    value={reelQuality}
                    onChange={(e) => setReelQuality(e.target.value)}
                    className="md:col-span-2 px-2.5 py-2.5 rounded-xl bg-zinc-950 border border-white/10"
                  >
                    <option value="1080p">1080p MP4</option>
                    <option value="720p">720p MP4</option>
                    <option value="best_mp4">Best MP4</option>
                    <option value="audio_mp3">Audio MP3</option>
                  </select>
                  <button
                    type="submit"
                    disabled={reelBusy || !reelUrl.trim()}
                    className="md:col-span-3 rounded-xl glow-btn text-zinc-950 font-bold py-2.5 px-4 disabled:opacity-40 cursor-pointer"
                  >
                    {reelBusy ? "Downloading…" : "↓ Download Reel"}
                  </button>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-zinc-400">
                  <span>Public URLs only • Respect platform terms &amp; creator rights (no DRM/login bypass).</span>
                  <button
                    type="button"
                    onClick={handlePreviewYtdlpCmd}
                    className="px-2.5 py-1 rounded-lg border border-white/15 bg-white/5 hover:bg-white/10 text-zinc-200 cursor-pointer"
                  >
                    Generate yt-dlp Command
                  </button>
                </div>

                {reelErr && (
                  <p className="text-xs text-red-400 bg-red-500/10 border border-red-500/20 rounded-lg px-3 py-2">
                    {reelErr}
                  </p>
                )}

                {reelCmd && (
                  <div className="space-y-1.5">
                    <div className="flex items-center justify-between text-[11px] text-zinc-400">
                      <span>Local CLI Command</span>
                      <button
                        type="button"
                        onClick={() => {
                          navigator.clipboard?.writeText(reelCmd);
                          showToast("yt-dlp command copied!");
                        }}
                        className="px-2 py-0.5 rounded bg-white/5 border border-white/10 text-zinc-200 cursor-pointer"
                      >
                        Copy
                      </button>
                    </div>
                    <pre className="text-[11px] p-3 rounded-xl bg-zinc-950 border border-white/10 overflow-x-auto whitespace-pre-wrap break-all">
                      {reelCmd}
                    </pre>
                  </div>
                )}
              </form>

              <div className="rounded-2xl border border-white/10 bg-[#0d0f15] p-4 space-y-2.5">
                <h3 className="text-sm font-semibold">Downloaded Reels &amp; Audio</h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                  {assets
                    .filter((a) => a.kind === "download" || a.kind === "audio")
                    .map((d) => (
                      <div
                        key={d.id}
                        className="rounded-xl border border-white/10 bg-white/[0.03] p-3 space-y-2 text-xs"
                      >
                        <div className="font-semibold truncate">{d.title || d.filename}</div>
                        <div className="text-zinc-400">
                          {d.duration}s • {(d.size_bytes / 1048576).toFixed(2)} MB
                        </div>
                        <div className="flex gap-1.5">
                          <a
                            href={d.video_url}
                            download={d.filename}
                            className="px-2.5 py-1 rounded-lg bg-white text-zinc-950 font-semibold"
                          >
                            ⬇ Save
                          </a>
                          {d.kind !== "audio" && (
                            <button
                              type="button"
                              onClick={() => {
                                setActiveAsset(d);
                                setSequence((p) => [...p, d]);
                                setView("create");
                                showToast("Opened in Cinema Stage & added to Scenebuilder!");
                              }}
                              className="px-2.5 py-1 rounded-lg border border-white/15 bg-white/5 cursor-pointer"
                            >
                              + Scenebuilder
                            </button>
                          )}
                        </div>
                      </div>
                    ))}
                  {!assets.some((a) => a.kind === "download" || a.kind === "audio") && (
                    <p className="text-xs text-zinc-500 col-span-full">
                      No downloaded reels yet — paste a public IG, YT, or FB link above.
                    </p>
                  )}
                </div>
              </div>
            </div>
          )}
        </main>

        {/* Floating Bottom Director Prompt Dock (Signature Kling AI × Google Flow Bar) */}
        <div className="fixed bottom-3 left-16 sm:left-52 right-0 px-3 sm:px-6 pointer-events-none z-20">
          <form
            onSubmit={handleGenerateShot}
            className="pointer-events-auto max-w-5xl mx-auto rounded-2xl border border-white/15 dock-glass p-3 space-y-2.5"
          >
            {/* Mode Switcher */}
            <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
              <div className="flex flex-wrap gap-1">
                {([
                  ["text_to_video", "Text → Video"],
                  ["frames_to_video", "Frames → Video"],
                  ["ingredients_to_video", "Ingredients → Video"],
                  ["extend", "Extend"],
                ] as const).map(([m, label]) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => setMode(m)}
                    className={`px-2.5 py-1 rounded-full border transition cursor-pointer ${
                      mode === m
                        ? "bg-white text-zinc-950 border-white font-semibold"
                        : "bg-white/5 text-zinc-300 border-white/10 hover:bg-white/10"
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>
              <div className="flex items-center gap-2">
                {mode === "frames_to_video" && (
                  <label className="px-2.5 py-1 rounded-full border border-dashed border-amber-400/50 text-amber-300 cursor-pointer">
                    {selectedFrameUrl ? "✓ Start Frame Ready" : "+ Upload Start Frame"}
                    <input type="file" accept="image/*" onChange={onUploadStartFrame} className="hidden" />
                  </label>
                )}
                {mode === "ingredients_to_video" && selectedElement && (
                  <span className="px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300">
                    Ingredient: {selectedElement.name}
                  </span>
                )}
              </div>
            </div>

            {/* Prompt + Dialogue Inputs */}
            <div className="grid grid-cols-1 md:grid-cols-12 gap-2">
              <textarea
                rows={2}
                value={prompt}
                onChange={(e) => setPrompt(e.target.value)}
                placeholder="Describe camera motion, lighting, characters, action..."
                className="md:col-span-7 text-xs sm:text-sm rounded-xl bg-black/40 border border-white/10 px-3 py-2 resize-none focus:outline-none focus:border-amber-400"
              />
              <textarea
                rows={2}
                value={dialogue}
                onChange={(e) => setDialogue(e.target.value)}
                placeholder="Spoken voiceover / dialogue line (Edge-TTS Hindi/Hinglish/EN)..."
                className="md:col-span-5 text-xs sm:text-sm rounded-xl bg-black/40 border border-white/10 px-3 py-2 resize-none focus:outline-none focus:border-amber-400"
              />
            </div>

            {/* Control Pills + Generate Button */}
            <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
              <select value={model} onChange={(e) => setModel(e.target.value)} className="rounded-lg bg-white/5 border border-white/10 px-2 py-1.5">
                {MODELS.map((m) => <option key={m.id} value={m.id} className="bg-zinc-900">{m.label}</option>)}
              </select>
              <select value={style} onChange={(e) => setStyle(e.target.value)} className="rounded-lg bg-white/5 border border-white/10 px-2 py-1.5">
                {STYLES.map((s) => <option key={s.id} value={s.id} className="bg-zinc-900">{s.label}</option>)}
              </select>
              <select value={aspect} onChange={(e) => setAspect(e.target.value)} className="rounded-lg bg-white/5 border border-white/10 px-2 py-1.5">
                <option value="9:16" className="bg-zinc-900">9:16</option>
                <option value="16:9" className="bg-zinc-900">16:9</option>
                <option value="1:1" className="bg-zinc-900">1:1</option>
              </select>
              <select value={camera} onChange={(e) => setCamera(e.target.value)} className="rounded-lg bg-white/5 border border-white/10 px-2 py-1.5">
                {CAMERAS.map((c) => <option key={c.id} value={c.id} className="bg-zinc-900">{c.label}</option>)}
              </select>
              <select value={grade} onChange={(e) => setGrade(e.target.value)} className="rounded-lg bg-white/5 border border-white/10 px-2 py-1.5">
                {GRADES.map((g) => <option key={g.id} value={g.id} className="bg-zinc-900">{g.label}</option>)}
              </select>
              <select value={voice} onChange={(e) => setVoice(e.target.value)} className="rounded-lg bg-white/5 border border-white/10 px-2 py-1.5">
                {VOICES.map((v) => <option key={v.id} value={v.id} className="bg-zinc-900">{v.label}</option>)}
              </select>
              <select value={duration} onChange={(e) => setDuration(Number(e.target.value))} className="rounded-lg bg-white/5 border border-white/10 px-2 py-1.5">
                {[4, 5, 8, 10].map((d) => <option key={d} value={d} className="bg-zinc-900">{d}s</option>)}
              </select>
              <label className="flex items-center gap-1 px-2 py-1 rounded-lg bg-white/5 border border-white/10 cursor-pointer">
                <input type="checkbox" checked={useAudioBed} onChange={(e) => setUseAudioBed(e.target.checked)} /> BGM
              </label>
              <label className="flex items-center gap-1 px-2 py-1 rounded-lg bg-white/5 border border-white/10 cursor-pointer">
                <input type="checkbox" checked={burnCaptions} onChange={(e) => setBurnCaptions(e.target.checked)} /> Subs
              </label>

              <button
                type="submit"
                disabled={generating}
                className="ml-auto px-5 py-1.5 rounded-xl glow-btn text-zinc-950 font-bold text-xs sm:text-sm disabled:opacity-50 cursor-pointer"
              >
                {generating ? "Rendering MP4…" : "✦ Generate"}
              </button>
            </div>
          </form>
        </div>
      </div>

      {/* Toast */}
      {toast && (
        <div className="fixed top-16 right-4 z-50 px-3.5 py-2 rounded-xl border border-white/15 bg-[#161820] text-xs font-medium shadow-2xl">
          {toast}
        </div>
      )}
    </div>
  );
}
