import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

function blinkScaleY(t: number, blinkTimes: number[]): number {
  for (const bt of blinkTimes) {
    const d = Math.abs(t - bt);
    if (d < 0.08) {
      return interpolate(d, [0, 0.08], [0.08, 1], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      });
    }
  }
  return 1;
}

export interface KawaiiDiaryCharacterProps {
  shotIndex?: number;
  durationInFrames?: number;
  accentHex?: string;
}

/**
 * Programmatic semi-chibi vector character for kawaii_ink_doodle mode.
 * Adapts cleanly across 9:16, 16:9, 1:1, and 21:9 compositions.
 */
export const KawaiiDiaryCharacter: React.FC<KawaiiDiaryCharacterProps> = ({
  shotIndex = 0,
  durationInFrames = 90,
  accentHex = "#F472B6",
}) => {
  const frame = useCurrentFrame();
  const { width, height, fps } = useVideoConfig();
  const t = frame / fps;
  const dur = Math.max(1.5, durationInFrames / fps);

  // Pen reveal on first shot, gentle spring pop on each shot
  const drawProgress =
    shotIndex === 0
      ? interpolate(t, [0.08, 0.7], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        })
      : 1;
  const popScale = spring({
    frame,
    fps,
    config: { damping: 15, stiffness: 130 },
  });

  const breathY = Math.sin(t * 2.1 + shotIndex * 0.7) * 4;
  const isSipShot = shotIndex % 2 === 1;
  const headTilt = isSipShot
    ? interpolate(t, [0.2, 0.8, Math.max(0.9, dur - 0.5), dur], [0, -3.5, -3.5, 0], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : Math.sin(t * 1.4 + shotIndex) * 1.6;

  const hairSway = Math.sin(t * 2.3 + shotIndex * 0.5) * 3.5;
  const eyeScaleY = blinkScaleY(t, [1.15, Math.max(2.2, dur * 0.62)]);
  const mugLiftY = isSipShot
    ? interpolate(t, [0.2, 0.7, Math.max(0.8, dur - 0.5), dur], [0, -13, -13, 0], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : 0;

  const steamOffset1 = (t * 18) % 34;
  const steamOffset2 = ((t + 0.9) * 18) % 34;
  const steamAlpha1 = interpolate(steamOffset1, [0, 10, 34], [0, 0.78, 0]);
  const steamAlpha2 = interpolate(steamOffset2, [0, 10, 34], [0, 0.78, 0]);

  const ink = "#141414";
  const paper = "#FFFFFF";
  const revealDash = 1400;
  const dashOffset = revealDash * (1 - drawProgress);

  const svgHeight = Math.round(height * 0.45);
  const svgWidth = Math.round(svgHeight * (600 / 720));

  return (
    <svg
      width={svgWidth}
      height={svgHeight}
      viewBox="0 0 600 720"
      style={{
        overflow: "visible",
        transform: `scale(${0.94 + 0.06 * popScale})`,
      }}
    >
      {/* Open diary prop beside character */}
      <g transform="translate(425, 608)">
        <path
          d="M 0 36 L 45 26 L 96 36 L 96 64 L 45 54 L 0 64 Z"
          fill={paper}
          stroke={ink}
          strokeWidth={3.5}
          strokeLinejoin="round"
        />
        <line x1={45} y1={26} x2={45} y2={54} stroke={ink} strokeWidth={3} />
        <line x1={12} y1={42} x2={34} y2={38} stroke={ink} strokeWidth={2.2} strokeLinecap="round" />
        <line x1={12} y1={51} x2={34} y2={47} stroke={ink} strokeWidth={2.2} strokeLinecap="round" />
        <line x1={56} y1={38} x2={82} y2={42} stroke={ink} strokeWidth={2.2} strokeLinecap="round" />
        <line x1={56} y1={47} x2={78} y2={50} stroke={ink} strokeWidth={2.2} strokeLinecap="round" />
        <path
          d="M 60 56 L 60 72 L 66 67 L 72 72 L 72 58"
          fill={accentHex}
          fillOpacity={0.25}
          stroke={ink}
          strokeWidth={2.3}
          strokeLinejoin="round"
        />
      </g>

      {/* Dashed baseline contact */}
      <ellipse
        cx={295}
        cy={672}
        rx={128}
        ry={15}
        fill={paper}
        stroke={ink}
        strokeWidth={3.2}
        strokeDasharray="10 7"
      />

      {/* Torso + Neck + Cozy Oversized Sweater */}
      <g transform={`translate(0, ${breathY * 0.6})`}>
        <rect x={277} y={404} width={36} height={68} rx={10} fill={paper} stroke={ink} strokeWidth={3.8} />
        <g stroke={ink} strokeWidth={2} strokeLinecap="round">
          <line x1={285} y1={422} x2={291} y2={430} />
          <line x1={293} y1={422} x2={299} y2={430} />
          <line x1={301} y1={422} x2={307} y2={430} />
        </g>

        <path
          d="M 190 666 C 185 570, 202 490, 238 468 L 352 468 C 388 490, 405 570, 400 666 Z"
          fill={paper}
          stroke={ink}
          strokeWidth={4.5}
          strokeLinejoin="round"
          strokeDasharray={revealDash}
          strokeDashoffset={dashOffset}
        />
        <path
          d="M 244 468 C 260 488, 330 488, 346 468 C 344 446, 246 446, 244 468 Z"
          fill={paper}
          stroke={ink}
          strokeWidth={4}
          strokeLinejoin="round"
        />
        <path d="M 222 575 Q 232 595 225 618" fill="none" stroke={ink} strokeWidth={2.4} strokeLinecap="round" />
        <path d="M 368 575 Q 358 595 365 618" fill="none" stroke={ink} strokeWidth={2.4} strokeLinecap="round" />
      </g>

      {/* Head & Hair */}
      <g transform={`translate(295, ${320 + breathY}) rotate(${headTilt})`}>
        <path
          d={`M -110 -22
              C -126 55, -133 ${128 + hairSway * 0.5}, -106 ${156 + hairSway}
              C -82 148, -70 132, -62 115
              L 62 115
              C 70 132, 82 148, 106 ${156 - hairSway}
              C 133 ${128 - hairSway * 0.5}, 126 55, 110 -22
              C 104 -112, 54 -144, 0 -144
              C -54 -144, -104 -112, -110 -22 Z`}
          fill={paper}
          stroke={ink}
          strokeWidth={4.8}
          strokeLinejoin="round"
          strokeDasharray={revealDash}
          strokeDashoffset={dashOffset}
        />
        <path
          d={`M -116 75 C -130 108, -134 ${135 + hairSway}, -120 ${155 + hairSway}`}
          fill="none"
          stroke={ink}
          strokeWidth={2.6}
          strokeLinecap="round"
        />
        <path
          d={`M 116 75 C 130 108, 134 ${135 - hairSway}, 120 ${155 - hairSway}`}
          fill="none"
          stroke={ink}
          strokeWidth={2.6}
          strokeLinecap="round"
        />

        {/* Face */}
        <path
          d="M -98 -16 C -100 -98, -56 -138, 0 -138 C 56 -138, 100 -98, 98 -16 C 96 58, 54 102, 0 102 C -54 102, -96 58, -98 -16 Z"
          fill={paper}
          stroke={ink}
          strokeWidth={4.5}
          strokeLinejoin="round"
          strokeDasharray={revealDash}
          strokeDashoffset={dashOffset}
        />
        <path d="M -97 -6 C -112 -10, -114 22, -94 24" fill={paper} stroke={ink} strokeWidth={3.8} strokeLinecap="round" />
        <path d="M 97 -6 C 112 -10, 114 22, 94 24" fill={paper} stroke={ink} strokeWidth={3.8} strokeLinecap="round" />

        {/* Bean-eyes */}
        <g transform="translate(-40, 8)">
          <ellipse cx={0} cy={0} rx={8.5} ry={11.5 * eyeScaleY} fill={ink} />
          {eyeScaleY > 0.5 ? <circle cx={-2.5} cy={-3.5} r={2.3} fill={paper} /> : null}
        </g>
        <g transform="translate(40, 8)">
          <ellipse cx={0} cy={0} rx={8.5} ry={11.5 * eyeScaleY} fill={ink} />
          {eyeScaleY > 0.5 ? <circle cx={-2.5} cy={-3.5} r={2.3} fill={paper} /> : null}
        </g>

        <path d="M -52 -18 Q -40 -24 -28 -18" fill="none" stroke={ink} strokeWidth={2.6} strokeLinecap="round" />
        <path d="M 28 -18 Q 40 -24 52 -18" fill="none" stroke={ink} strokeWidth={2.6} strokeLinecap="round" />

        {/* Cheek blush ticks */}
        <g stroke={accentHex} strokeWidth={2.5} strokeLinecap="round" opacity={0.85}>
          <line x1={-66} y1={28} x2={-60} y2={38} />
          <line x1={-57} y1={28} x2={-51} y2={38} />
          <line x1={-48} y1={28} x2={-42} y2={38} />
          <line x1={42} y1={28} x2={48} y2={38} />
          <line x1={51} y1={28} x2={57} y2={38} />
          <line x1={60} y1={28} x2={66} y2={38} />
        </g>

        <path
          d={isSipShot ? "M -10 34 Q 0 42 10 34" : "M -13 31 Q 0 45 13 31"}
          fill="none"
          stroke={ink}
          strokeWidth={3.3}
          strokeLinecap="round"
        />

        {/* Bangs */}
        <path
          d="M -100 -24 C -94 -84, -52 -136, 0 -136 C 52 -136, 94 -84, 100 -24 C 86 -50, 74 -70, 62 -46 C 50 -74, 34 -88, 22 -42 C 12 -74, 0 -88, -6 -40 C -18 -78, -36 -86, -46 -44 C -60 -74, -78 -62, -100 -24 Z"
          fill={paper}
          stroke={ink}
          strokeWidth={4}
          strokeLinejoin="round"
        />
        <path
          d={`M -4 -136 C -14 -165, ${14 + hairSway * 0.8} -176, ${22 + hairSway} -156`}
          fill="none"
          stroke={ink}
          strokeWidth={3.2}
          strokeLinecap="round"
        />
      </g>

      {/* Oversized Sleeves + Steaming Mug */}
      <g transform={`translate(0, ${breathY * 0.5 + mugLiftY})`}>
        <g transform="translate(295, 558)">
          <path
            d={`M -16 ${-40 - steamOffset1} Q -22 ${-49 - steamOffset1} -14 ${-58 - steamOffset1}`}
            fill="none"
            stroke={ink}
            strokeWidth={2.4}
            strokeLinecap="round"
            opacity={steamAlpha1}
          />
          <path
            d={`M 16 ${-42 - steamOffset2} Q 22 ${-51 - steamOffset2} 14 ${-60 - steamOffset2}`}
            fill="none"
            stroke={ink}
            strokeWidth={2.4}
            strokeLinecap="round"
            opacity={steamAlpha2}
          />
          <path d="M 38 -16 C 58 -16, 58 20, 38 20" fill="none" stroke={ink} strokeWidth={4} strokeLinecap="round" />
          <path d="M -38 -28 L 38 -28 L 34 26 C 32 38, -32 38, -34 26 Z" fill={paper} stroke={ink} strokeWidth={4.2} strokeLinejoin="round" />
          <ellipse cx={0} cy={-28} rx={38} ry={8} fill={paper} stroke={ink} strokeWidth={3.6} />
          <path
            d="M 0 12 C -12 3, -9 -9, 0 -2 C 9 -9, 12 3, 0 12 Z"
            fill={accentHex}
            fillOpacity={0.28}
            stroke={ink}
            strokeWidth={2.3}
            strokeLinejoin="round"
          />
        </g>

        <path
          d="M 192 505 C 168 545, 178 594, 224 596 L 266 592 C 276 590, 278 552, 264 550 L 228 552"
          fill={paper}
          stroke={ink}
          strokeWidth={4.2}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <path
          d="M 398 505 C 422 545, 412 594, 366 596 L 324 592 C 314 590, 312 552, 326 550 L 362 552"
          fill={paper}
          stroke={ink}
          strokeWidth={4.2}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </g>
    </svg>
  );
};
