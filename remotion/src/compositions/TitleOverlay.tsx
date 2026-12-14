import React from 'react';
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { loadFont } from '@remotion/google-fonts/PlusJakartaSans';

const { fontFamily } = loadFont('normal', {
  weights: ['500', '700', '800'],
  subsets: ['latin', 'latin-ext'],
});

export interface TitleOverlayProps {
  baslik: string;
  alt_baslik?: string;
  okul_adi: string;
  ana_renk: string;
  ikincil_renk: string;
  yazi_rengi: string;
}

export const TitleOverlay: React.FC<TitleOverlayProps> = ({
  baslik,
  alt_baslik,
  okul_adi,
  ana_renk,
  ikincil_renk,
  yazi_rengi,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const cardSpring = spring({
    frame,
    fps,
    config: { damping: 14, stiffness: 135, mass: 0.8 },
  });

  const pillSpring = spring({
    frame: Math.max(0, frame - 4),
    fps,
    config: { damping: 14, stiffness: 150, mass: 0.75 },
  });

  const titleSpring = spring({
    frame: Math.max(0, frame - 7),
    fps,
    config: { damping: 15, stiffness: 120, mass: 0.85 },
  });

  const barSpring = spring({
    frame: Math.max(0, frame - 12),
    fps,
    config: { damping: 16, stiffness: 110 },
  });

  const exitProgress = interpolate(
    frame,
    [durationInFrames - 16, durationInFrames - 1],
    [0, 1],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
  );

  const masterOpacity = cardSpring * (1 - exitProgress);
  const cardTranslateY =
    interpolate(cardSpring, [0, 1], [44, 0]) - exitProgress * 28;
  const cardScale =
    interpolate(cardSpring, [0, 1], [0.94, 1]) *
    interpolate(exitProgress, [0, 1], [1, 0.96]);

  const pillText =
    alt_baslik && alt_baslik.trim().length > 0
      ? alt_baslik.trim()
      : okul_adi;

  const titleSize = baslik.length > 34 ? 52 : baslik.length > 24 ? 58 : 66;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: 'transparent',
        fontFamily,
      }}
    >
      {/* Top protective gradient scrim for effortless readability */}
      <AbsoluteFill
        style={{
          opacity: masterOpacity,
          background:
            'linear-gradient(180deg, rgba(10,14,22,0.72) 0%, rgba(10,14,22,0.28) 38%, rgba(10,14,22,0) 62%)',
        }}
      />

      <AbsoluteFill
        style={{
          justifyContent: 'flex-start',
          alignItems: 'center',
          paddingTop: 280,
          paddingLeft: 64,
          paddingRight: 64,
        }}
      >
        <div
          style={{
            position: 'relative',
            width: '100%',
            maxWidth: 940,
            opacity: masterOpacity,
            transform: `translateY(${cardTranslateY}px) scale(${cardScale})`,
            background:
              'linear-gradient(145deg, rgba(20, 25, 34, 0.84) 0%, rgba(15, 19, 27, 0.72) 100%)',
            border: '1.5px solid rgba(255, 255, 255, 0.22)',
            borderRadius: 32,
            padding: '38px 44px 36px 44px',
            boxShadow: '0 28px 70px rgba(0, 0, 0, 0.48)',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'flex-start',
            gap: 20,
            overflow: 'hidden',
          }}
        >
          {/* Glowing top accent bar */}
          <div
            style={{
              position: 'absolute',
              top: 0,
              left: 0,
              width: `${interpolate(barSpring, [0, 1], [0, 100])}%`,
              height: 7,
              background: `linear-gradient(90deg, ${ana_renk} 0%, ${ikincil_renk} 100%)`,
            }}
          />

          {/* Category / Class Badge Pill */}
          <div
            style={{
              opacity: pillSpring,
              transform: `translateY(${interpolate(pillSpring, [0, 1], [14, 0])}px)`,
              display: 'inline-flex',
              alignItems: 'center',
              gap: 12,
              background: `linear-gradient(135deg, ${ana_renk} 0%, ${ana_renk}DD 100%)`,
              color: yazi_rengi,
              padding: '10px 24px',
              borderRadius: 999,
              fontSize: 26,
              fontWeight: 700,
              letterSpacing: '0.04em',
              textTransform: 'uppercase',
              boxShadow: '0 10px 24px rgba(0,0,0,0.28)',
              border: '1px solid rgba(255,255,255,0.22)',
            }}
          >
            <span
              style={{
                width: 11,
                height: 11,
                borderRadius: '50%',
                backgroundColor: ikincil_renk,
                boxShadow: `0 0 10px ${ikincil_renk}`,
                display: 'inline-block',
              }}
            />
            <span>{pillText}</span>
          </div>

          {/* Masked Slide-Up Kinetic Headline */}
          <div style={{ overflow: 'hidden', width: '100%' }}>
            <div
              style={{
                transform: `translateY(${interpolate(titleSpring, [0, 1], [72, 0])}px)`,
                opacity: titleSpring,
                color: yazi_rengi,
                fontSize: titleSize,
                fontWeight: 800,
                lineHeight: 1.15,
                letterSpacing: '-0.02em',
                textShadow: '0 4px 20px rgba(0,0,0,0.35)',
              }}
            >
              {baslik}
            </div>
          </div>

          {/* Subtle School Footer Line */}
          <div
            style={{
              opacity: barSpring,
              display: 'flex',
              alignItems: 'center',
              gap: 14,
              width: '100%',
              marginTop: 2,
            }}
          >
            <div
              style={{
                width: interpolate(barSpring, [0, 1], [0, 72]),
                height: 4,
                borderRadius: 999,
                backgroundColor: ikincil_renk,
              }}
            />
            <span
              style={{
                color: 'rgba(255, 255, 255, 0.78)',
                fontSize: 22,
                fontWeight: 500,
                letterSpacing: '0.08em',
                textTransform: 'uppercase',
              }}
            >
              {okul_adi}
            </span>
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
