import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Pause, Play, RotateCcw, Volume2, VolumeX } from 'lucide-react';
import { BrandConfig, PlanPreview } from '../types';

interface Props {
  config: BrandConfig;
  baslik: string;
  altBaslik: string;
  mod: 'kirp' | 'cerceve';
  ilerlemeCubugu: boolean;
  plan: PlanPreview | null;
  logoVersion: number;
}

type PreviewTab = 'sim' | 'baslik' | 'logo' | 'kapanis';

export const PhonePreview: React.FC<Props> = ({
  config,
  baslik,
  altBaslik,
  mod,
  ilerlemeCubugu,
  plan,
  logoVersion,
}) => {
  const [tab, setTab] = useState<PreviewTab>('sim');
  const [playing, setPlaying] = useState(false);
  const [muted, setMuted] = useState(false);
  const [simTime, setSimTime] = useState(0);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const rafRef = useRef<number | null>(null);
  const lastTickRef = useRef<number>(0);

  const totalSimDur = plan?.total_with_outro || 15;
  const collageDur = plan?.target_duration || 12;

  useEffect(() => {
    setPlaying(false);
    setSimTime(0);
    if (audioRef.current) {
      audioRef.current.pause();
    }
  }, [plan?.music_file, plan?.timeline.length]);

  useEffect(() => {
    if (!playing) {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      if (audioRef.current) audioRef.current.pause();
      return;
    }

    if (audioRef.current && plan?.music_url) {
      audioRef.current.muted = muted;
      const targetAudioTime = (plan.music_start_sec || 0) + simTime;
      if (Math.abs(audioRef.current.currentTime - targetAudioTime) > 0.35) {
        audioRef.current.currentTime = targetAudioTime;
      }
      audioRef.current.play().catch(() => {});
    }

    lastTickRef.current = performance.now();
    const tick = (now: number) => {
      const dt = (now - lastTickRef.current) / 1000;
      lastTickRef.current = now;
      setSimTime((prev) => {
        const next = prev + dt;
        if (next >= totalSimDur) {
          setPlaying(false);
          return 0;
        }
        return next;
      });
      rafRef.current = requestAnimationFrame(tick);
    };
    rafRef.current = requestAnimationFrame(tick);

    return () => {
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
    };
  }, [playing, totalSimDur, plan?.music_url, plan?.music_start_sec, muted]);

  useEffect(() => {
    if (audioRef.current) audioRef.current.muted = muted;
  }, [muted]);

  const activeClip = useMemo(() => {
    if (!plan || plan.timeline.length === 0) return null;
    if (tab === 'sim') {
      return (
        plan.timeline.find(
          (item) => simTime >= item.start_at && simTime < item.start_at + item.duration
        ) || plan.timeline[plan.timeline.length - 1]
      );
    }
    return plan.timeline[0];
  }, [plan, simTime, tab]);

  const inOutro = tab === 'kapanis' || (tab === 'sim' && simTime >= collageDur);
  const showTitleOverlay =
    tab === 'baslik' || (tab === 'sim' && simTime >= 0.15 && simTime <= 3.65);

  const logoSrc = config.has_logo ? `/api/brand/logo-file?v=${logoVersion}` : '';
  const previewScale = 270 / 1080;
  const scaledLogoPx = Math.max(20, Math.round((config.logo_boyutu || 156) * previewScale));

  const logoPosStyle: React.CSSProperties = useMemo(() => {
    const padX = 11;
    const topY = 26;
    const botY = 36;
    if (config.logo_konumu === 'sag_ust') return { top: topY, right: padX };
    if (config.logo_konumu === 'sol_alt') return { bottom: botY, left: padX };
    if (config.logo_konumu === 'sag_alt') return { bottom: botY, right: padX };
    return { top: topY, left: padX };
  }, [config.logo_konumu]);

  const displayTitle = baslik.trim() || 'Pergel Robot Çalışmaları';
  const displaySub = altBaslik.trim() || config.okul_adi;
  const progressPct = tab === 'sim' ? Math.min(100, (simTime / collageDur) * 100) : 55;

  return (
    <div className="flex flex-col items-center gap-3.5">
      {/* Light-First Segmented Preview Mode Tabs */}
      <div className="flex flex-wrap justify-center gap-1 rounded-xl border border-slate-200/90 bg-slate-100/90 p-1 text-xs dark:border-slate-800 dark:bg-slate-800/80">
        {[
          { id: 'sim', label: '▶ Simülasyon' },
          { id: 'baslik', label: 'Başlık' },
          { id: 'logo', label: 'Logo' },
          { id: 'kapanis', label: 'Kapanış' },
        ].map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => {
              setTab(t.id as PreviewTab);
              if (t.id !== 'sim') setPlaying(false);
            }}
            className={`rounded-lg px-2.5 py-1.5 font-semibold transition ${
              tab === t.id
                ? 'bg-white text-indigo-700 shadow-sm ring-1 ring-slate-200/80 dark:bg-indigo-600 dark:text-white dark:ring-0'
                : 'text-slate-600 hover:text-slate-900 dark:text-slate-300 dark:hover:text-white'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* 9:16 Phone Bezel */}
      <div
        className="relative overflow-hidden rounded-[30px] border-[6px] border-slate-800 bg-slate-950 shadow-[0_24px_60px_-14px_rgba(15,23,42,0.28)] ring-1 ring-slate-900/10 select-none dark:border-slate-700"
        style={{ width: 270, height: 480 }}
      >
        {!inOutro ? (
          <>
            {activeClip?.thumb_url ? (
              <div className="relative h-full w-full overflow-hidden">
                {mod === 'cerceve' && (
                  <img
                    src={activeClip.thumb_url}
                    alt=""
                    className="absolute inset-0 h-full w-full scale-110 object-cover blur-md brightness-75"
                  />
                )}
                <img
                  src={activeClip.thumb_url}
                  alt={activeClip.filename}
                  className={`relative h-full w-full transition-transform duration-700 ${
                    mod === 'cerceve' ? 'object-contain' : 'object-cover'
                  } ${playing ? 'scale-105' : 'scale-100'}`}
                />
              </div>
            ) : (
              <div className="flex h-full w-full items-center justify-center bg-gradient-to-br from-slate-800 to-slate-950 text-xs text-slate-300">
                Medya seçin
              </div>
            )}

            {showTitleOverlay && (
              <div
                className="pointer-events-none absolute inset-x-0 top-0 h-60"
                style={{
                  background:
                    'linear-gradient(180deg, rgba(10,14,22,0.75) 0%, rgba(10,14,22,0.28) 55%, rgba(10,14,22,0) 100%)',
                }}
              />
            )}

            {config.logo_goster && logoSrc && (
              <img
                src={logoSrc}
                alt="Okul Logosu"
                className="pointer-events-none absolute z-20 drop-shadow-md"
                style={{
                  width: scaledLogoPx,
                  opacity: config.logo_opaklik ?? 0.94,
                  ...logoPosStyle,
                }}
              />
            )}

            {showTitleOverlay && (
              <div
                className="pointer-events-none absolute inset-x-4 z-10 overflow-hidden rounded-xl border border-white/20 px-3.5 py-3 shadow-xl backdrop-blur-sm"
                style={{
                  top: 74,
                  background:
                    'linear-gradient(145deg, rgba(20, 25, 34, 0.86) 0%, rgba(15, 19, 27, 0.75) 100%)',
                }}
              >
                <div
                  className="absolute inset-x-0 top-0 h-1"
                  style={{
                    background: `linear-gradient(90deg, ${config.ana_renk}, ${config.ikincil_renk})`,
                  }}
                />
                <div
                  className="mb-1.5 inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-[9px] font-bold uppercase tracking-wider"
                  style={{
                    backgroundColor: config.ana_renk,
                    color: config.yazi_rengi,
                  }}
                >
                  <span
                    className="h-1.5 w-1.5 rounded-full"
                    style={{ backgroundColor: config.ikincil_renk }}
                  />
                  {displaySub}
                </div>
                <div
                  className="text-base font-extrabold leading-tight"
                  style={{ color: config.yazi_rengi }}
                >
                  {displayTitle}
                </div>
                <div className="mt-1.5 flex items-center gap-1.5">
                  <div
                    className="h-0.5 w-5 rounded-full"
                    style={{ backgroundColor: config.ikincil_renk }}
                  />
                  <span className="text-[7px] font-medium uppercase tracking-widest text-white/75">
                    {config.okul_adi}
                  </span>
                </div>
              </div>
            )}

            {tab === 'sim' && activeClip && (
              <div className="pointer-events-none absolute bottom-4 left-3 z-20 rounded-md bg-black/60 px-2 py-0.5 text-[9px] text-white/95 backdrop-blur-xs">
                {activeClip.filename} • {activeClip.transition}
              </div>
            )}

            {ilerlemeCubugu && (
              <div className="absolute inset-x-0 bottom-0 z-20 h-1 bg-black/30">
                <div
                  className="h-full transition-all duration-100"
                  style={{
                    width: `${progressPct}%`,
                    backgroundColor: config.ikincil_renk,
                  }}
                />
              </div>
            )}
          </>
        ) : (
          <div
            className="relative flex h-full w-full flex-col items-center justify-center px-5 text-center"
            style={{
              backgroundColor: config.arka_plan_renk,
              background: `radial-gradient(circle at 50% 34%, ${config.ana_renk}44 0%, ${config.arka_plan_renk} 68%)`,
            }}
          >
            <div
              className="pointer-events-none absolute h-48 w-48 rounded-full border border-dashed"
              style={{ borderColor: `${config.ikincil_renk}44` }}
            />
            {logoSrc ? (
              <img
                src={logoSrc}
                alt="Logo"
                className="mb-3 h-20 w-20 object-contain drop-shadow-lg"
              />
            ) : (
              <div
                className="mb-3 flex h-16 w-16 items-center justify-center rounded-full text-xl font-black text-white"
                style={{
                  background: `linear-gradient(135deg, ${config.ana_renk}, ${config.ikincil_renk})`,
                }}
              >
                {config.okul_adi.slice(0, 2).toUpperCase()}
              </div>
            )}
            <div
              className="text-sm font-extrabold leading-tight"
              style={{ color: config.yazi_rengi }}
            >
              {config.okul_adi}
            </div>
            {config.slogan && (
              <div
                className="mt-1.5 text-[10px] leading-snug opacity-85"
                style={{ color: config.yazi_rengi }}
              >
                {config.slogan}
              </div>
            )}
            <div
              className="my-2.5 h-0.5 w-10 rounded-full"
              style={{
                background: `linear-gradient(90deg, ${config.ana_renk}, ${config.ikincil_renk})`,
              }}
            />
            {config.instagram && (
              <div
                className="rounded-full border px-3 py-1 text-[10px] font-bold"
                style={{
                  borderColor: config.ikincil_renk,
                  color: config.yazi_rengi,
                  backgroundColor: 'rgba(255,255,255,0.08)',
                }}
              >
                {config.instagram}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Simulation Controls */}
      {tab === 'sim' && (
        <div className="flex w-full max-w-[270px] flex-col gap-2">
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => setPlaying((p) => !p)}
              disabled={!plan || plan.timeline.length === 0}
              className="flex flex-1 items-center justify-center gap-1.5 rounded-xl bg-indigo-600 px-3 py-2 text-xs font-semibold text-white shadow-sm shadow-indigo-600/25 transition hover:bg-indigo-500 disabled:opacity-40"
            >
              {playing ? <Pause size={14} /> : <Play size={14} />}
              {playing ? 'Duraklat' : 'Anlık Önizle (0 sn)'}
            </button>
            <button
              type="button"
              onClick={() => {
                setPlaying(false);
                setSimTime(0);
              }}
              className="rounded-xl border border-slate-200 bg-white p-2 text-slate-600 shadow-xs transition hover:border-indigo-300 hover:bg-indigo-50/50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
              title="Başa Sar"
            >
              <RotateCcw size={14} />
            </button>
            <button
              type="button"
              onClick={() => setMuted((m) => !m)}
              className="rounded-xl border border-slate-200 bg-white p-2 text-slate-600 shadow-xs transition hover:border-indigo-300 hover:bg-indigo-50/50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300"
              title="Sesi Aç/Kapat"
            >
              {muted ? <VolumeX size={14} /> : <Volume2 size={14} />}
            </button>
          </div>
          <input
            type="range"
            min={0}
            max={totalSimDur}
            step={0.1}
            value={simTime}
            onChange={(e) => setSimTime(parseFloat(e.target.value))}
            className="h-1.5 w-full cursor-pointer accent-indigo-600"
          />
          <div className="flex justify-between text-[11px] font-medium text-slate-500 dark:text-slate-400">
            <span>{simTime.toFixed(1)}s</span>
            <span>Toplam ~{totalSimDur.toFixed(1)}s (Kapanış dahil)</span>
          </div>
        </div>
      )}

      {plan?.music_url && <audio ref={audioRef} src={plan.music_url} preload="metadata" />}
    </div>
  );
};
