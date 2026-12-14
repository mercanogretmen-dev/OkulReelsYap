import React from 'react';
import { Composition } from 'remotion';
import { TitleOverlay, TitleOverlayProps } from './compositions/TitleOverlay';
import { OutroCard, OutroCardProps } from './compositions/OutroCard';

const defaultTitleProps: TitleOverlayProps = {
  baslik: 'Robotik Kodlama Atölyesi',
  alt_baslik: '5. Sınıf STEM Dersi',
  okul_adi: 'Örnek Okul',
  ana_renk: '#1D4ED8',
  ikincil_renk: '#F59E0B',
  yazi_rengi: '#FFFFFF',
};

const defaultOutroProps: OutroCardProps = {
  okul_adi: 'Örnek Okul',
  instagram: '@ornekokul',
  slogan: 'Geleceği Birlikte Şekillendiriyoruz',
  ana_renk: '#1D4ED8',
  ikincil_renk: '#F59E0B',
  arka_plan_renk: '#0F172A',
  yazi_rengi: '#FFFFFF',
  hasLogo: false,
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="TitleOverlay"
        component={TitleOverlay}
        durationInFrames={105}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={defaultTitleProps}
      />
      <Composition
        id="OutroCard"
        component={OutroCard}
        durationInFrames={90}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={defaultOutroProps}
      />
    </>
  );
};
