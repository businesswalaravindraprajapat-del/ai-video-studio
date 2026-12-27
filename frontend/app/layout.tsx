import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "FlowForge Studio — Kling AI & Google Flow–Style AI Video Workspace",
  description:
    "Text-to-Video, Frames-to-Video, Ingredients/Elements, Scenebuilder timeline, multi-character Edge-TTS voices, round-robin free-tier queue, and real FFmpeg MP4 rendering.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased selection:bg-amber-500/30 selection:text-white">
        {children}
      </body>
    </html>
  );
}
