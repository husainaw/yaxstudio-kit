import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";

interface KineticCaptionProps {
  text: string;
  durationInFrames: number;
  styleMode?: "outline" | "box" | "kinetic" | "diary" | "none";
  diaryMode?: boolean;
  fontSize?: number;
  marginV?: number;
  highlightColor?: string;
}

export const KineticCaption: React.FC<KineticCaptionProps> = ({
  text,
  durationInFrames,
  styleMode = "outline",
  diaryMode = false,
  fontSize = 52,
  marginV = 320,
  highlightColor = "#F6C96E",
}) => {
  const frame = useCurrentFrame();
  const { width } = useVideoConfig();

  if (styleMode === "none" || !text.trim()) return null;

  const words = text.trim().split(/\s+/);
  // Split into 2 balanced caption cards if more than 10 words
  const chunks: string[][] =
    words.length > 10
      ? [words.slice(0, Math.ceil(words.length / 2)), words.slice(Math.ceil(words.length / 2))]
      : [words];

  const padStart = 8;
  const padEnd = 10;
  const activeSpan = Math.max(15, durationInFrames - padStart - padEnd);
  const localFrame = frame - padStart;
  if (localFrame < 0 || localFrame > activeSpan) return null;

  const chunkDur = activeSpan / chunks.length;
  const chunkIdx = Math.min(chunks.length - 1, Math.floor(localFrame / chunkDur));
  const chunkWords = chunks[chunkIdx];
  const chunkLocal = localFrame - chunkIdx * chunkDur;

  const wordIndex = Math.min(
    chunkWords.length - 1,
    Math.floor((chunkLocal / chunkDur) * chunkWords.length)
  );

  const fadeOpacity = interpolate(
    chunkLocal,
    [0, 6, Math.max(7, chunkDur - 6), chunkDur],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  const isBox = styleMode === "box";
  const isDiary = (diaryMode || styleMode === "diary") && !isBox;

  return (
    <AbsoluteFill
      style={{
        justifyContent: "flex-end",
        alignItems: "center",
        paddingBottom: isDiary ? Math.min(marginV, 220) : marginV,
        paddingLeft: Math.round(width * 0.08),
        paddingRight: Math.round(width * 0.08),
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          opacity: fadeOpacity,
          textAlign: "center",
          fontFamily: isDiary
            ? "'Trebuchet MS', 'Segoe UI', sans-serif"
            : "Georgia, 'DejaVu Serif', serif",
          fontWeight: 700,
          fontSize: isDiary ? Math.min(fontSize, 48) : fontSize,
          lineHeight: 1.32,
          padding: isBox ? "16px 26px" : "8px 12px",
          borderRadius: isBox ? 14 : 0,
          backgroundColor: isBox ? "rgba(15, 13, 12, 0.78)" : "transparent",
          boxShadow: isBox ? "0 10px 30px rgba(0,0,0,0.45)" : "none",
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          gap: "0px 12px",
        }}
      >
        {chunkWords.map((w, i) => {
          const isActive = i === wordIndex;
          const isPast = i < wordIndex;
          const wordColor = isDiary
            ? isActive || isPast
              ? "#141414"
              : "rgba(20, 20, 20, 0.42)"
            : isActive
              ? highlightColor
              : isPast
                ? "#FAF6EE"
                : "rgba(250, 246, 238, 0.84)";

          return (
            <span
              key={i}
              style={{
                color: wordColor,
                transform: isActive ? "scale(1.06)" : "scale(1)",
                display: "inline-block",
                borderBottom: isDiary && isActive ? `4px solid ${highlightColor}` : "none",
                paddingBottom: isDiary && isActive ? 2 : 0,
                textShadow: isDiary
                  ? "none"
                  : isBox
                    ? "0 2px 6px rgba(0,0,0,0.8)"
                    : "0 0 8px rgba(0,0,0,0.95), 0 4px 12px rgba(0,0,0,0.95), -2px -2px 0 #0D0B0A, 2px -2px 0 #0D0B0A, -2px 2px 0 #0D0B0A, 2px 2px 0 #0D0B0A",
              }}
            >
              {w}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
