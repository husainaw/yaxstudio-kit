import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";

interface DoodleParticlesProps {
  seed?: number;
  accentHex?: string;
  count?: number;
}

function seededRand(seed: number): number {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
}

/**
 * Hand-drawn floating hearts, sparkles, and stars for kawaii_ink_doodle.
 * Respects safe margins and avoids the bottom caption strip.
 */
export const DoodleParticles: React.FC<DoodleParticlesProps> = ({
  seed = 1,
  accentHex = "#F472B6",
  count = 7,
}) => {
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();
  const t = frame / fps;

  const items = React.useMemo(() => {
    return Array.from({ length: count }).map((_, i) => {
      const s = seed * 97 + i * 13;
      const onLeft = i % 2 === 0;
      const nx = onLeft
        ? 0.12 + seededRand(s + 1) * 0.14
        : 0.74 + seededRand(s + 1) * 0.14;
      const ny = 0.22 + seededRand(s + 2) * 0.34;
      const kinds: Array<"heart" | "sparkle" | "star"> = ["sparkle", "heart", "star"];
      return {
        kind: kinds[i % kinds.length],
        x: nx * width,
        y: ny * height,
        size: Math.round(Math.min(width, height) * (0.024 + seededRand(s + 3) * 0.014)),
        phase: seededRand(s + 4) * Math.PI * 2,
        accent: i % 3 === 1,
        delay: i * 0.28,
      };
    });
  }, [count, height, seed, width]);

  return (
    <svg
      width={width}
      height={height}
      viewBox={`0 0 ${width} ${height}`}
      style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
    >
      {items.map((item, idx) => {
        const localT = t - item.delay;
        if (localT < 0) return null;

        const fadeIn = interpolate(localT, [0, 0.4], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });
        const floatY = -Math.min(36, localT * 8) + Math.sin(t * 2.1 + item.phase) * 8;
        const floatX = Math.cos(t * 1.4 + item.phase) * 6;
        const rot = Math.sin(t * 1.7 + item.phase) * 10;
        const strokeColor = item.accent ? accentHex : "#141414";

        return (
          <g
            key={idx}
            transform={`translate(${item.x + floatX}, ${item.y + floatY}) rotate(${rot})`}
            opacity={fadeIn * 0.9}
          >
            {item.kind === "heart" ? (
              <path
                d={`M 0 ${item.size * 0.32}
                   C ${-item.size * 0.55} ${-item.size * 0.05}, ${-item.size * 0.42} ${-item.size * 0.52}, 0 ${-item.size * 0.18}
                   C ${item.size * 0.42} ${-item.size * 0.52}, ${item.size * 0.55} ${-item.size * 0.05}, 0 ${item.size * 0.32} Z`}
                fill={item.accent ? "rgba(244, 114, 182, 0.16)" : "none"}
                stroke={strokeColor}
                strokeWidth={3}
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            ) : item.kind === "sparkle" ? (
              <g stroke={strokeColor} strokeWidth={2.8} strokeLinecap="round">
                <line x1={0} y1={-item.size * 0.55} x2={0} y2={item.size * 0.55} />
                <line x1={-item.size * 0.55} y1={0} x2={item.size * 0.55} y2={0} />
                <line
                  x1={-item.size * 0.32}
                  y1={-item.size * 0.32}
                  x2={item.size * 0.32}
                  y2={item.size * 0.32}
                />
                <line
                  x1={item.size * 0.32}
                  y1={-item.size * 0.32}
                  x2={-item.size * 0.32}
                  y2={item.size * 0.32}
                />
              </g>
            ) : (
              <path
                d={`M 0 ${-item.size * 0.5} L ${item.size * 0.14} ${-item.size * 0.14} L ${item.size * 0.5} 0 L ${item.size * 0.14} ${item.size * 0.14} L 0 ${item.size * 0.5} L ${-item.size * 0.14} ${item.size * 0.14} L ${-item.size * 0.5} 0 L ${-item.size * 0.14} ${-item.size * 0.14} Z`}
                fill="none"
                stroke={strokeColor}
                strokeWidth={2.6}
                strokeLinejoin="round"
              />
            )}
          </g>
        );
      })}
    </svg>
  );
};
