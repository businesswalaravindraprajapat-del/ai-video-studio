import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI Video Studio — Free Hybrid Text-to-Video & Movie Pipeline",
  description:
    "Auto script expansion, free-tier round-robin video queue (Veo 3.1, Dreamina, Kling, Hailuo, Runway), local ComfyUI Wan 2.2 & LTX-2.5 workflows, Edge-TTS audio, and FFmpeg stitching.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
