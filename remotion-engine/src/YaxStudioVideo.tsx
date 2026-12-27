import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  Sequence,
  Video,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import manifest from "./manifest.json";
import { InkParticles } from "./components/InkParticles";
import { KineticCaption } from "./components/KineticCaption";
import { HandBoilFilter } from "./components/HandBoilFilter";
import { DoodleParticles } from "./components/DoodleParticles";
import { KawaiiDiaryCharacter } from "./components/KawaiiDiaryCharacter";

interface ShotData {
  id: string;
  duration: number;
  camera: string;
  accent_color: string;
  vo_text: string;
  media_src: string | null;
  media_type: string;
  audio_src: string | null;
}

interface ManifestData {
  project_title: string;
  episode_label: string;
  visual_style?: string;
  doodle_mode?: "auto" | "hybrid" | "programmatic";
  paper_overlay?: boolean;
  enable_ink_particles?: boolean;
  enable_doodle_particles?: boolean;
  enable_line_boil?: boolean;
  vignette_opacity?: number;
  width: number;
  height: number;
  fps: number;
  subtitle_style?: "outline" | "box" | "kinetic" | "diary" | "none";
  subtitle_margin_v?: number;
  subtitle_font_size?: number;
  title_duration?: number;
  thumbnail_src?: string | null;
  bgm_src?: string | null;
  shots: ShotData[];
}

const projectManifest = manifest as ManifestData;

function accentToHex(accent: string, isKawaii = false): string {
  const a = accent.toLowerCase();
  if (isKawaii && (a.includes("pink") || a.includes("blush") || a.includes("rose") || a.includes("warm") || a.includes("heart"))) {
    return "#F472B6";
  }
  if (a.includes("crimson") || a.includes("red")) return "#E8564A";
  if (a.includes("jade") || a.includes("emerald") || a.includes("turquoise")) return "#4AD4B3";
  if (a.includes("indigo") || a.includes("blue")) return "#7DA4E8";
  return isKawaii ? "#F472B6" : "#F6C96E";
}

const TitleCard: React.FC<{
  title: string;
  episode: string;
  durationInFrames: number;
  isKawaii?: boolean;
  thumbnailSrc?: string | null;
}> = ({ title, episode, durationInFrames, isKawaii = false, thumbnailSrc = null }) => {
  const frame = useCurrentFrame();
  const { width } = useVideoConfig();

  if (thumbnailSrc) {
    const thumbFadeOut = interpolate(
      frame,
      [Math.max(0, durationInFrames - 18), durationInFrames],
      [1, 0],
      { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
    );
    const thumbScale = interpolate(frame, [0, durationInFrames], [1.0, 1.03]);
    return (
      <AbsoluteFill style={{ opacity: thumbFadeOut, overflow: "hidden" }}>
        <Img
          src={staticFile(thumbnailSrc)}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            transform: `scale(${thumbScale})`,
          }}
        />
      </AbsoluteFill>
    );
  }

  const opacity = interpolate(
    frame,
    [0, 16, durationInFrames - 14, durationInFrames],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  const scale = interpolate(frame, [0, durationInFrames], [0.96, 1.03]);
  const lineWidth = interpolate(frame, [6, 26], [0, Math.round(width * 0.28)], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  if (isKawaii) {
    return (
      <AbsoluteFill
        style={{
          backgroundColor: "#FFFFFF",
          justifyContent: "center",
          alignItems: "center",
          padding: "0 80px",
        }}
      >
        <div style={{ opacity, transform: `scale(${scale})`, textAlign: "center" }}>
          <div
            style={{
              fontFamily: "'Trebuchet MS', 'Segoe UI', sans-serif",
              fontSize: Math.max(22, Math.round(width / 42)),
              color: "#141414",
              opacity: 0.65,
              letterSpacing: "4px",
              textTransform: "uppercase",
              marginBottom: 20,
            }}
          >
            {episode}
          </div>
          <div
            style={{
              fontFamily: "'Trebuchet MS', 'Segoe UI', sans-serif",
              fontSize: Math.max(40, Math.round(width / 19)),
              fontWeight: 700,
              color: "#141414",
              letterSpacing: "0.5px",
              lineHeight: 1.25,
            }}
          >
            {title}
          </div>
          <div
            style={{
              width: lineWidth,
              height: 4,
              backgroundColor: "#F472B6",
              borderRadius: 4,
              margin: "24px auto",
            }}
          />
        </div>
      </AbsoluteFill>
    );
  }

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#090808",
        justifyContent: "center",
        alignItems: "center",
        padding: "0 80px",
      }}
    >
      <div style={{ opacity, transform: `scale(${scale})`, textAlign: "center" }}>
        <div
          style={{
            fontFamily: "Georgia, 'DejaVu Serif', serif",
            fontSize: Math.max(42, Math.round(width / 19)),
            fontWeight: 700,
            color: "#F4EFE4",
            letterSpacing: "1.5px",
            lineHeight: 1.25,
          }}
        >
          {title}
        </div>
        <div
          style={{
            width: lineWidth,
            height: 3,
            background: "linear-gradient(90deg, transparent, #D8B064, transparent)",
            margin: "26px auto",
          }}
        />
        <div
          style={{
            fontFamily: "Georgia, 'DejaVu Serif', serif",
            fontSize: Math.max(26, Math.round(width / 32)),
            color: "#C9BDA6",
            letterSpacing: "4px",
            textTransform: "uppercase",
          }}
        >
          {episode}
        </div>
      </div>
    </AbsoluteFill>
  );
};

const ShuimoShot: React.FC<{ shot: ShotData; index: number; durationInFrames: number }> = ({
  shot,
  index,
  durationInFrames,
}) => {
  const frame = useCurrentFrame();
  const progress = frame / Math.max(1, durationInFrames);

  let scale = 1.04;
  let tx = 0;
  let ty = 0;

  if (shot.media_type === "image") {
    switch (shot.camera) {
      case "slow_dolly_in":
        scale = interpolate(progress, [0, 1], [1.0, 1.13]);
        break;
      case "slow_dolly_out":
        scale = interpolate(progress, [0, 1], [1.14, 1.01]);
        break;
      case "lateral_pan_right":
        scale = 1.11;
        tx = interpolate(progress, [0, 1], [-35, 35]);
        break;
      case "lateral_pan_left":
        scale = 1.11;
        tx = interpolate(progress, [0, 1], [35, -35]);
        break;
      case "dramatic_push_eyes":
        scale = interpolate(progress, [0, 1], [1.0, 1.18]);
        ty = interpolate(progress, [0, 1], [0, 28]);
        break;
      default:
        scale = interpolate(progress, [0, 1], [1.0, 1.09]);
    }
  }

  // Organic Ink-Bleed fade-in / fade-out
  const fade = interpolate(
    frame,
    [0, 16, Math.max(17, durationInFrames - 16), durationInFrames],
    [0, 1, 1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  const { width, height } = useVideoConfig();
  const visualStyle = projectManifest.visual_style || "shuimo_ink_wash";
  const isKawaii = visualStyle === "kawaii_ink_doodle";
  const accentHex = accentToHex(shot.accent_color || (isKawaii ? "pink" : "warm gold"), isKawaii);
  const enableInkParticles =
    projectManifest.enable_ink_particles ??
    (visualStyle === "shuimo_ink_wash" || visualStyle === "anime_metaphor");
  const enableDoodleParticles = projectManifest.enable_doodle_particles ?? isKawaii;
  const enableLineBoil = projectManifest.enable_line_boil ?? isKawaii;
  const vignetteOpacity = projectManifest.vignette_opacity ?? (isKawaii ? 0 : 0.58);
  const useProgrammaticDoodle =
    isKawaii &&
    (projectManifest.doodle_mode === "programmatic" || !shot.media_src);

  const baselineY = Math.round(height * 0.735);
  const charTop = Math.round(baselineY - height * 0.426);

  return (
    <AbsoluteFill style={{ backgroundColor: isKawaii ? "#FFFFFF" : "#0B0A09", opacity: fade }}>
      <AbsoluteFill
        style={{
          filter: enableLineBoil ? "url(#kawaii-boil)" : undefined,
          transform: `scale(${scale}) translate3d(${tx}px, ${ty}px, 0)`,
        }}
      >
        {useProgrammaticDoodle ? (
          <AbsoluteFill style={{ backgroundColor: "#FFFFFF" }}>
            <div
              style={{
                position: "absolute",
                left: 0,
                right: 0,
                top: charTop,
                display: "flex",
                justifyContent: "center",
              }}
            >
              <KawaiiDiaryCharacter
                shotIndex={index}
                durationInFrames={durationInFrames}
                accentHex={accentHex}
              />
            </div>
            <svg
              width={width}
              height={height}
              viewBox={`0 0 ${width} ${height}`}
              style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
            >
              <path
                d={`M ${Math.round(width * 0.1)} ${baselineY} Q ${Math.round(width * 0.5)} ${baselineY - 5} ${Math.round(width * 0.9)} ${baselineY}`}
                fill="none"
                stroke="#141414"
                strokeWidth={4}
                strokeLinecap="round"
              />
            </svg>
          </AbsoluteFill>
        ) : shot.media_src && shot.media_type === "video" ? (
          <Video
            src={staticFile(shot.media_src)}
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
            muted
          />
        ) : shot.media_src ? (
          <Img
            src={staticFile(shot.media_src)}
            style={{ width: "100%", height: "100%", objectFit: "cover" }}
          />
        ) : null}

        {enableDoodleParticles ? (
          <DoodleParticles seed={index + 1} accentHex={accentHex} count={7} />
        ) : null}
      </AbsoluteFill>

      {/* Style-aware vignette (disabled on kawaii_ink_doodle, subtle on clean styles, richer on Shuimo/Documentary) */}
      {vignetteOpacity > 0 ? (
        <AbsoluteFill
          style={{
            background: `radial-gradient(circle at center, transparent 52%, rgba(10, 9, 8, ${vignetteOpacity}) 100%)`,
            pointerEvents: "none",
          }}
        />
      ) : null}

      {/* Style-aware foreground particles (enabled for Shuimo & Anime-Metaphor) */}
      {enableInkParticles ? (
        <InkParticles seed={index + 1} accentHex={accentHex} count={16} />
      ) : null}

      {/* Word-by-word Kinetic Caption (clean diary mode on kawaii_ink_doodle) */}
      <KineticCaption
        text={shot.vo_text}
        durationInFrames={durationInFrames}
        styleMode={projectManifest.subtitle_style || "outline"}
        diaryMode={isKawaii}
        fontSize={projectManifest.subtitle_font_size || 52}
        marginV={projectManifest.subtitle_margin_v || 340}
        highlightColor={accentHex}
      />

      {/* Per-shot VO Audio */}
      {shot.audio_src ? <Audio src={staticFile(shot.audio_src)} /> : null}
    </AbsoluteFill>
  );
};

export const YaxStudioVideo: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames, fps } = useVideoConfig();
  const titleFrames = Math.round((projectManifest.title_duration || 2.2) * fps);
  const overlapFrames = Math.round(0.6 * fps);

  const isKawaii = (projectManifest.visual_style || "shuimo_ink_wash") === "kawaii_ink_doodle";
  const enableLineBoil = projectManifest.enable_line_boil ?? isKawaii;

  let cursor = titleFrames - overlapFrames;

  return (
    <AbsoluteFill style={{ backgroundColor: isKawaii ? "#FFFFFF" : "#080808" }}>
      {enableLineBoil ? <HandBoilFilter id="kawaii-boil" boilFps={6} cycleSteps={4} scale={1.35} /> : null}

      <Sequence from={0} durationInFrames={titleFrames}>
        <TitleCard
          title={projectManifest.project_title}
          episode={projectManifest.episode_label}
          durationInFrames={titleFrames}
          isKawaii={isKawaii}
          thumbnailSrc={projectManifest.thumbnail_src}
        />
      </Sequence>

      {projectManifest.shots.map((shot, idx) => {
        const durFrames = Math.round(shot.duration * fps);
        const startFrame = Math.max(0, cursor);
        cursor += durFrames - overlapFrames;
        return (
          <Sequence key={shot.id} from={startFrame} durationInFrames={durFrames}>
            <ShuimoShot shot={shot} index={idx} durationInFrames={durFrames} />
          </Sequence>
        );
      })}

      {/* Style-aware Progress Line */}
      <div
        style={{
          position: "absolute",
          bottom: isKawaii ? 145 : 0,
          left: isKawaii ? 140 : 0,
          right: isKawaii ? 140 : undefined,
          height: isKawaii ? 3 : 5,
          backgroundColor: isKawaii ? "rgba(20, 20, 20, 0.10)" : "transparent",
          width: isKawaii ? undefined : `${(frame / Math.max(1, durationInFrames)) * 100}%`,
          background: isKawaii ? undefined : "linear-gradient(90deg, #8B6933, #F6C96E)",
          opacity: isKawaii ? 1 : 0.85,
        }}
      >
        {isKawaii ? (
          <div
            style={{
              height: 3,
              width: `${(frame / Math.max(1, durationInFrames)) * 100}%`,
              backgroundColor: "#141414",
              borderRadius: 2,
            }}
          />
        ) : null}
      </div>

      {projectManifest.bgm_src ? <Audio src={staticFile(projectManifest.bgm_src)} volume={0.18} loop /> : null}
    </AbsoluteFill>
  );
};
