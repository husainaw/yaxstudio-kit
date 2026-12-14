import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";

interface HandBoilFilterProps {
  id?: string;
  boilFps?: number;
  cycleSteps?: number;
  scale?: number;
}

/**
 * Deterministic SVG pen line-boil filter for kawaii_ink_doodle.
 * Steps the turbulence seed from (frame / fps) so renders are 100% reproducible.
 */
export const HandBoilFilter: React.FC<HandBoilFilterProps> = ({
  id = "kawaii-boil",
  boilFps = 6,
  cycleSteps = 4,
  scale = 1.35,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const seed = (Math.floor(t * boilFps) % cycleSteps) + 1;

  return (
    <svg
      width={0}
      height={0}
      style={{ position: "absolute", pointerEvents: "none" }}
      aria-hidden="true"
    >
      <defs>
        <filter id={id} x="-5%" y="-5%" width="110%" height="110%">
          <feTurbulence
            type="fractalNoise"
            baseFrequency="0.024"
            numOctaves={2}
            seed={seed}
            result="noise"
          />
          <feDisplacementMap
            in="SourceGraphic"
            in2="noise"
            scale={scale}
            xChannelSelector="R"
            yChannelSelector="G"
          />
        </filter>
      </defs>
    </svg>
  );
};
