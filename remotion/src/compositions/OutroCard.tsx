import React from 'react';
import {
  AbsoluteFill,
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { loadFont } from '@remotion/google-fonts/PlusJakartaSans';

const { fontFamily } = loadFont('normal', {
  weights: ['500', '700', '800'],
  subsets: ['latin', 'latin-ext'],
});

export interface OutroCardProps {
  okul_adi: string;
  instagram: string;
  slogan: string;
  ana_renk: string;
  ikincil_renk: string;
  arka_plan_renk: string;
  yazi_rengi: string;
  hasLogo: boolean;
}

function getInitials(name: string): string {
  const parts = name
    .trim()
    .split(/\s+/)
    .filter(Boolean);
  if (parts.length === 0) return 'OK';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return (parts[0][0] + parts[1][0]).toUpperCase();
}

export const OutroCard: React.FC<OutroCardProps> = ({
  okul_adi,
  instagram,
  slogan,
  ana_renk,
  ikincil_renk,
  arka_plan_renk,
  yazi_rengi,
  hasLogo,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const logoSpring = spring({
    frame,
    fps,
    config: { damping: 12, stiffness: 125, mass: 0.85 },
  });

  const textSpring = spring({
    frame: Math.max(0, frame - 8),
    fps,
    config: { damping: 14, stiffness: 120, mass: 0.85 },
  });

  const handleSpring = spring({
    frame: Math.max(0, frame - 15),
    fps,
    config: { damping: 14, stiffness: 130, mass: 0.8 },
  });

  const fadeIn = interpolate(frame, [0, 8], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const fadeOut = interpolate(
    frame,
    [durationInFrames - 10, durationInFrames - 1],
    [1, 0],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' }
  );

  const ringRotate = interpolate(frame, [0, durationInFrames], [0, 28]);
  const initials = getInitials(okul_adi);

  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(circle at 50% 34%, ${ana_renk}44 0%, ${arka_plan_renk} 68%)`,
        backgroundColor: arka_plan_renk,
        justifyContent: 'center',
        alignItems: 'center',
        padding: 76,
        fontFamily,
        opacity: fadeIn * fadeOut,
      }}
    >
      {/* Subtle ambient glow behind crest */}
      <div
        style={{
          position: 'absolute',
          top: 410,
          width: 440,
          height: 440,
          borderRadius: '50%',
          background: `radial-gradient(circle, ${ikincil_renk}38 0%, transparent 70%)`,
          transform: `scale(${interpolate(logoSpring, [0, 1], [0.6, 1.08])})`,
        }}
      />

      {/* Subtle animated decorative rings */}
      <div
        style={{
          position: 'absolute',
          width: 780,
          height: 780,
          borderRadius: '50%',
          border: `1.5px dashed ${ikincil_renk}44`,
          transform: `scale(${interpolate(logoSpring, [0, 1], [0.75, 1])}) rotate(${ringRotate}deg)`,
        }}
      />
      <div
        style={{
          position: 'absolute',
          width: 980,
          height: 980,
          borderRadius: '50%',
          border: `1px solid ${yazi_rengi}16`,
          transform: `scale(${interpolate(logoSpring, [0, 1], [0.8, 1])})`,
        }}
      />

      <div
        style={{
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          textAlign: 'center',
          gap: 32,
          zIndex: 2,
        }}
      >
        {/* Crest / Logo directly displayed without double-circle cropping */}
        <div
          style={{
            transform: `scale(${interpolate(logoSpring, [0, 1], [0.55, 1])})`,
            opacity: logoSpring,
            width: 280,
            height: 280,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            filter: 'drop-shadow(0 22px 42px rgba(0, 0, 0, 0.55))',
          }}
        >
          {hasLogo ? (
            <Img
              src={staticFile('logo.png')}
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'contain',
              }}
            />
          ) : (
            <div
              style={{
                width: 240,
                height: 240,
                borderRadius: '50%',
                background: `linear-gradient(135deg, ${ana_renk} 0%, ${ikincil_renk} 100%)`,
                border: `4px solid ${yazi_rengi}44`,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <span
                style={{
                  color: yazi_rengi,
                  fontSize: 88,
                  fontWeight: 800,
                  letterSpacing: '0.04em',
                }}
              >
                {initials}
              </span>
            </div>
          )}
        </div>

        {/* School Name & Slogan */}
        <div
          style={{
            opacity: textSpring,
            transform: `translateY(${interpolate(textSpring, [0, 1], [30, 0])}px)`,
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            gap: 16,
          }}
        >
          <div
            style={{
              color: yazi_rengi,
              fontSize: 60,
              fontWeight: 800,
              letterSpacing: '-0.015em',
              lineHeight: 1.15,
              textShadow: '0 4px 20px rgba(0,0,0,0.35)',
            }}
          >
            {okul_adi}
          </div>
          {slogan && (
            <div
              style={{
                color: `${yazi_rengi}D8`,
                fontSize: 32,
                fontWeight: 500,
                maxWidth: 800,
                lineHeight: 1.4,
              }}
            >
              {slogan}
            </div>
          )}
        </div>

        {/* Gold Accent Divider */}
        <div
          style={{
            width: `${interpolate(textSpring, [0, 1], [0, 160])}px`,
            height: 6,
            borderRadius: 999,
            background: `linear-gradient(90deg, ${ana_renk} 0%, ${ikincil_renk} 100%)`,
          }}
        />

        {/* Instagram Pill with Icon */}
        {instagram && (
          <div
            style={{
              opacity: handleSpring,
              transform: `translateY(${interpolate(handleSpring, [0, 1], [22, 0])}px) scale(${interpolate(handleSpring, [0, 1], [0.92, 1])})`,
              backgroundColor: 'rgba(255, 255, 255, 0.10)',
              border: `2px solid ${ikincil_renk}`,
              color: yazi_rengi,
              padding: '18px 40px',
              borderRadius: 999,
              fontSize: 34,
              fontWeight: 700,
              letterSpacing: '0.02em',
              boxShadow: '0 14px 36px rgba(0, 0, 0, 0.35)',
              display: 'inline-flex',
              alignItems: 'center',
              gap: 16,
            }}
          >
            <svg
              width="34"
              height="34"
              viewBox="0 0 24 24"
              fill="none"
              stroke={ikincil_renk}
              strokeWidth="2.2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <rect x="2" y="2" width="20" height="20" rx="5" ry="5" />
              <path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z" />
              <line x1="17.5" y1="6.5" x2="17.51" y2="6.5" />
            </svg>
            <span>{instagram}</span>
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};
