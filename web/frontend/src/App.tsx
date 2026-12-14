import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  ArrowDown,
  ArrowUp,
  ChevronDown,
  ChevronUp,
  Clock,
  Copy,
  Download,
  Eye,
  EyeOff,
  Film,
  FolderOpen,
  Moon,
  Music,
  RefreshCw,
  Save,
  Settings2,
  Sparkles,
  Square,
  Sun,
  Trash2,
  Upload,
  X,
  Zap,
} from 'lucide-react';
import { BrandMusicTab } from './components/BrandMusicTab';
import { OutputsTab } from './components/OutputsTab';
import { PhonePreview } from './components/PhonePreview';
import {
  BrandConfig,
  CaptionResult,
  JobStatus,
  MediaItem,
  MusicTrack,
  OutputVideo,
  PlanPreview,
  StudioMediaSelection,
  StudioPreset,
} from './types';

type TopTab = 'studio' | 'outputs' | 'brand';

export default function App() {
  const [dark, setDark] = useState(false);
  const [activeTab, setActiveTab] = useState<TopTab>('studio');
  const [config, setConfig] = useState<BrandConfig | null>(null);
  const [mediaList, setMediaList] = useState<MediaItem[]>([]);
  const [selections, setSelections] = useState<StudioMediaSelection[]>([]);
  const [musicList, setMusicList] = useState<MusicTrack[]>([]);
  const [outputs, setOutputs] = useState<OutputVideo[]>([]);
  const [presets, setPresets] = useState<StudioPreset[]>([]);
  const [logoVersion, setLogoVersion] = useState(1);

  // Autonomous-first primary inputs
  const [baslik, setBaslik] = useState('Pergel Robot Çalışmaları');
  const [altBaslik, setAltBaslik] = useState('5. Sınıflar Robotik ve STEM');
  const [showAdvanced, setShowAdvanced] = useState(false);

  // Advanced studio controls
  const [konu, setKonu] = useState('');
  const [ciktiAdi, setCiktiAdi] = useState('');
  const [sureMode, setSureMode] = useState<'auto' | 'manual'>('auto');
  const [manualSure, setManualSure] = useState(25);
  const [mod, setMod] = useState<'kirp' | 'cerceve'>('kirp');
  const [fotoHareket, setFotoHareket] = useState<'karisik' | 'yakinlas' | 'uzaklas' | 'sabit'>('karisik');
  const [gecisPaketi, setGecisPaketi] = useState('otomatik');
  const [ozelGecisler, setOzelGecisler] = useState<string[]>([]);
  const [gecisSuresi, setGecisSuresi] = useState<string>('');
  const [muzikModu, setMuzikModu] = useState<'otomatik' | 'secili' | 'muziksiz'>('otomatik');
  const [muzikDosya, setMuzikDosya] = useState('');
  const [muzikBaslangicMode, setMuzikBaslangicMode] = useState<'auto' | 'manual'>('auto');
  const [manualMuzikBaslangic, setManualMuzikBaslangic] = useState(0);
  const [ortamSesi, setOrtamSesi] = useState(0);
  const [stabilize, setStabilize] = useState(true);
  const [hizliGrafik, setHizliGrafik] = useState(false);
  const [renkIyilestirme, setRenkIyilestirme] = useState(true);
  const [lutAktif, setLutAktif] = useState(true);
  const [ilerlemeCubugu, setIlerlemeCubugu] = useState(true);
  const [kalite, setKalite] = useState<'yuksek' | 'dengeli' | 'taslak'>('yuksek');

  // Per-clip trim popover & drag state
  const [editingClip, setEditingClip] = useState<string | null>(null);
  const [dragIdx, setDragIdx] = useState<number | null>(null);
  const [uploadingMedia, setUploadingMedia] = useState(false);
  const [presetName, setPresetName] = useState('');

  // Live plan preview, job tracking, completed output tools
  const [plan, setPlan] = useState<PlanPreview | null>(null);
  const [job, setJob] = useState<JobStatus | null>(null);
  const [showLogs, setShowLogs] = useState(false);
  const [completedFile, setCompletedFile] = useState<string | null>(null);
  const [captions, setCaptions] = useState<CaptionResult | null>(null);
  const [captionTone, setCaptionTone] = useState<'samimi' | 'kurumsal' | 'kisa'>('samimi');
  const [copiedCaption, setCopiedCaption] = useState(false);
  const [quickSwapMusic, setQuickSwapMusic] = useState('');
  const [quickSwapping, setQuickSwapping] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);

  // GitHub Auto-Update state
  const [updateModalOpen, setUpdateModalOpen] = useState(false);
  const [updateInfo, setUpdateInfo] = useState<{
    configured: boolean;
    current_version: string;
    github_repo: string;
    latest_version?: string;
    has_update: boolean;
    release_notes?: string;
    download_url?: string | null;
    asset_size_mb?: number;
    error?: string;
  } | null>(null);
  const [repoInput, setRepoInput] = useState('');
  const [checkingUpdate, setCheckingUpdate] = useState(false);
  const [dlState, setDlState] = useState<{
    status: string;
    percent: number;
    message: string;
    error?: string | null;
  } | null>(null);

  const pollTimer = useRef<number | null>(null);

  const loadAll = useCallback(async () => {
    setLoadError(null);
    try {
      const [cfgRes, medRes, musRes, outRes, preRes] = await Promise.all([
        fetch('/api/config'),
        fetch('/api/media'),
        fetch('/api/music'),
        fetch('/api/outputs'),
        fetch('/api/presets'),
      ]);
      if (!cfgRes.ok) throw new Error(`Sunucu yanıtı: ${cfgRes.status}`);
      const cfg: BrandConfig = await cfgRes.json();
      const med: MediaItem[] = medRes.ok ? await medRes.json() : [];
      const mus: MusicTrack[] = musRes.ok ? await musRes.json() : [];
      const out: OutputVideo[] = outRes.ok ? await outRes.json() : [];
      const pre: StudioPreset[] = preRes.ok ? await preRes.json() : [];

      setConfig(cfg);
      setStabilize(cfg.stabilizasyon ?? true);
      setRenkIyilestirme(cfg.renk_iyilestirme ?? true);
      setIlerlemeCubugu(cfg.ilerleme_cubugu ?? true);
      setOrtamSesi(Math.round((cfg.ortam_sesi_seviyesi ?? 0) * 100));

      setMediaList(med);
      setSelections((prev) => {
        const prevMap = new Map(prev.map((p) => [p.filename, p]));
        const next: StudioMediaSelection[] = [];
        for (const p of prev) {
          if (med.some((m) => m.filename === p.filename)) next.push(p);
        }
        for (const m of med) {
          if (!prevMap.has(m.filename)) {
            next.push({ filename: m.filename, included: true });
          }
        }
        return next;
      });

      setMusicList(mus);
      if (!muzikDosya && mus[0]) setMuzikDosya(mus[0].dosya);
      if (!quickSwapMusic && mus[0]) setQuickSwapMusic(mus[0].dosya);
      setOutputs(out);
      setPresets(pre);
    } catch (err) {
      setLoadError(
        err instanceof Error
          ? err.message
          : 'Yerel sunucuya bağlanılamadı. Lütfen baslat.bat veya Okul Reels Stüdyosu uygulamasını başlatın.'
      );
    }
  }, [muzikDosya, quickSwapMusic]);

  useEffect(() => {
    loadAll();
    fetch('/api/update/status')
      .then((r) => (r.ok ? r.json() : null))
      .then((u) => {
        if (u) {
          setUpdateInfo(u);
          setRepoInput(u.github_repo || '');
        }
      })
      .catch(() => {});
  }, [loadAll]);

  const mediaMap = useMemo(
    () => new Map(mediaList.map((m) => [m.filename, m])),
    [mediaList]
  );

  const activeItems = useMemo(
    () => selections.filter((s) => s.included && mediaMap.has(s.filename)),
    [selections, mediaMap]
  );

  useEffect(() => {
    if (!config) return;
    const t = window.setTimeout(async () => {
      try {
        const res = await fetch('/api/plan-preview', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            baslik,
            alt_baslik: altBaslik,
            konu,
            media_items: activeItems.map((it) => ({
              filename: it.filename,
              duration: it.duration ? parseFloat(it.duration) : undefined,
            })),
            sure: sureMode === 'auto' ? 'auto' : manualSure,
            gecis_paketi: gecisPaketi,
            ozel_gecisler: ozelGecisler,
            gecis_suresi: gecisSuresi ? parseFloat(gecisSuresi) : undefined,
            muzik_modu: muzikModu,
            muzik_dosya: muzikDosya,
            muzik_baslangic: muzikBaslangicMode === 'auto' ? 'auto' : manualMuzikBaslangic,
          }),
        });
        if (res.ok) setPlan(await res.json());
      } catch {
        // ignore transient preview error
      }
    }, 260);
    return () => clearTimeout(t);
  }, [
    config,
    baslik,
    altBaslik,
    konu,
    activeItems,
    sureMode,
    manualSure,
    gecisPaketi,
    ozelGecisler,
    gecisSuresi,
    muzikModu,
    muzikDosya,
    muzikBaslangicMode,
    manualMuzikBaslangic,
  ]);

  useEffect(() => {
    if (!job || job.status !== 'running') {
      if (pollTimer.current) clearInterval(pollTimer.current);
      return;
    }
    pollTimer.current = window.setInterval(async () => {
      const res = await fetch(`/api/jobs/${job.job_id}`);
      if (!res.ok) return;
      const updated: JobStatus = await res.json();
      setJob(updated);
      if (updated.status !== 'running') {
        clearInterval(pollTimer.current!);
        if (updated.status === 'completed' && updated.output_file) {
          setCompletedFile(updated.output_file);
          const outRes = await fetch('/api/outputs');
          setOutputs(await outRes.json());
          const capRes = await fetch('/api/caption', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              baslik: updated.baslik,
              alt_baslik: updated.alt_baslik,
              konu: updated.konu,
            }),
          });
          setCaptions(await capRes.json());
        }
      }
    }, 750);
    return () => {
      if (pollTimer.current) clearInterval(pollTimer.current);
    };
  }, [job]);

  const handleUploadMedia = async (files: FileList | null) => {
    if (!files || files.length === 0) return;
    setUploadingMedia(true);
    try {
      const fd = new FormData();
      Array.from(files).forEach((f) => fd.append('files', f));
      await fetch('/api/media/upload', { method: 'POST', body: fd });
      await loadAll();
    } finally {
      setUploadingMedia(false);
    }
  };

  const moveItem = (idx: number, dir: -1 | 1) => {
    const target = idx + dir;
    if (target < 0 || target >= selections.length) return;
    const copy = [...selections];
    [copy[idx], copy[target]] = [copy[target], copy[idx]];
    setSelections(copy);
  };

  const handleDropReorder = (dropIdx: number) => {
    if (dragIdx === null || dragIdx === dropIdx) return;
    const copy = [...selections];
    const [moved] = copy.splice(dragIdx, 1);
    copy.splice(dropIdx, 0, moved);
    setSelections(copy);
    setDragIdx(null);
  };

  const startRender = async (isDraft: boolean) => {
    if (activeItems.length === 0) {
      alert('Lütfen en az 1 video veya fotoğraf seçin.');
      return;
    }
    setCompletedFile(null);
    setCaptions(null);
    const payload = {
      baslik: baslik.trim() || 'Okul Etkinliği',
      alt_baslik: altBaslik.trim(),
      konu: konu.trim(),
      cikti_yolu: ciktiAdi.trim()
        ? `cikti/${ciktiAdi.trim().replace(/\.mp4$/i, '')}.mp4`
        : undefined,
      is_draft: isDraft,
      media_items: activeItems.map((it) => ({
        filename: it.filename,
        start_sec: it.start_sec ? parseFloat(it.start_sec) : undefined,
        duration: it.duration ? parseFloat(it.duration) : undefined,
      })),
      sure: sureMode === 'auto' ? 'auto' : manualSure,
      mod,
      foto_hareket: fotoHareket,
      gecis_paketi: gecisPaketi,
      ozel_gecisler: ozelGecisler,
      gecis_suresi: gecisSuresi ? parseFloat(gecisSuresi) : undefined,
      muzik_modu: muzikModu,
      muzik_dosya: muzikDosya,
      muzik_baslangic: muzikBaslangicMode === 'auto' ? 'auto' : manualMuzikBaslangic,
      ortam_sesi: ortamSesi / 100,
      stabilize,
      hizli_grafik: hizliGrafik,
      renk_iyilestirme: renkIyilestirme,
      lut_aktif: lutAktif,
      ilerleme_cubugu: ilerlemeCubugu,
      kalite,
    };

    const res = await fetch('/api/render', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const started: JobStatus = await res.json();
    setJob(started);
  };

  const saveCurrentPreset = async () => {
    if (!presetName.trim()) return;
    const res = await fetch('/api/presets', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: presetName.trim(),
        settings: {
          altBaslik,
          konu,
          sureMode,
          manualSure,
          mod,
          fotoHareket,
          gecisPaketi,
          ozelGecisler,
          gecisSuresi,
          muzikModu,
          muzikDosya,
          ortamSesi,
          stabilize,
          hizliGrafik,
          renkIyilestirme,
          lutAktif,
          ilerlemeCubugu,
          kalite,
        },
      }),
    });
    setPresets(await res.json());
    setPresetName('');
  };

  const applyPreset = (p: StudioPreset) => {
    const s = p.settings as Record<string, unknown>;
    if (typeof s.altBaslik === 'string') setAltBaslik(s.altBaslik);
    if (typeof s.konu === 'string') setKonu(s.konu);
    if (s.sureMode === 'auto' || s.sureMode === 'manual') setSureMode(s.sureMode);
    if (typeof s.manualSure === 'number') setManualSure(s.manualSure);
    if (s.mod === 'kirp' || s.mod === 'cerceve') setMod(s.mod);
    if (typeof s.fotoHareket === 'string')
      setFotoHareket(s.fotoHareket as typeof fotoHareket);
    if (typeof s.gecisPaketi === 'string') setGecisPaketi(s.gecisPaketi);
    if (Array.isArray(s.ozelGecisler)) setOzelGecisler(s.ozelGecisler as string[]);
    if (typeof s.gecisSuresi === 'string') setGecisSuresi(s.gecisSuresi);
    if (s.muzikModu === 'otomatik' || s.muzikModu === 'secili' || s.muzikModu === 'muziksiz')
      setMuzikModu(s.muzikModu);
    if (typeof s.muzikDosya === 'string') setMuzikDosya(s.muzikDosya);
    if (typeof s.ortamSesi === 'number') setOrtamSesi(s.ortamSesi);
    if (typeof s.stabilize === 'boolean') setStabilize(s.stabilize);
    if (typeof s.hizliGrafik === 'boolean') setHizliGrafik(s.hizliGrafik);
    if (typeof s.renkIyilestirme === 'boolean') setRenkIyilestirme(s.renkIyilestirme);
    if (typeof s.lutAktif === 'boolean') setLutAktif(s.lutAktif);
    if (typeof s.ilerlemeCubugu === 'boolean') setIlerlemeCubugu(s.ilerlemeCubugu);
    if (s.kalite === 'yuksek' || s.kalite === 'dengeli' || s.kalite === 'taslak')
      setKalite(s.kalite);
  };

  const handleQuickSwap = async () => {
    if (!completedFile || !quickSwapMusic) return;
    setQuickSwapping(true);
    try {
      const res = await fetch('/api/outputs/swap-music', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          video_filename: completedFile,
          music_filename: quickSwapMusic,
        }),
      });
      const data = await res.json();
      if (data.filename) {
        setCompletedFile(data.filename);
        const outRes = await fetch('/api/outputs');
        setOutputs(await outRes.json());
      }
    } finally {
      setQuickSwapping(false);
    }
  };

  if (!config) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-[#F7F9FC] px-4 text-center text-slate-700">
        {loadError ? (
          <div className="max-w-md space-y-3 rounded-2xl border border-rose-200 bg-white p-6 shadow-sm">
            <div className="text-base font-bold text-rose-600">Sunucuya Bağlanılamadı</div>
            <p className="text-xs leading-relaxed text-slate-600">
              Yerel sunucu şu an çalışmıyor olabilir. Lütfen klasördeki{' '}
              <strong>baslat.bat</strong> dosyasına (veya kurduğunuz{' '}
              <strong>Okul Reels Stüdyosu</strong> kısayoluna) çift tıklayıp tekrar deneyin.
            </p>
            <div className="rounded-lg bg-slate-50 px-3 py-1.5 text-[11px] text-slate-500">
              {loadError}
            </div>
            <button
              type="button"
              onClick={loadAll}
              className="rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-500"
            >
              Tekrar Dene
            </button>
          </div>
        ) : (
          <div className="text-sm font-medium">Okul Reels Stüdyosu yükleniyor...</div>
        )}
      </div>
    );
  }

  const cardCls =
    'rounded-2xl border border-slate-200/90 bg-white shadow-[0_6px_28px_-10px_rgba(15,23,42,0.08)] dark:border-slate-800 dark:bg-slate-900/65 dark:shadow-none';
  const inputCls =
    'w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 outline-none transition focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100';
  const pillActive =
    'bg-indigo-600 text-white shadow-sm shadow-indigo-600/20';
  const pillIdle =
    'border border-slate-200 bg-white text-slate-700 hover:border-indigo-300 hover:bg-indigo-50/40 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300';

  return (
    <div className={dark ? 'dark' : ''}>
      <div className="min-h-screen bg-[#F7F9FC] bg-[radial-gradient(ellipse_at_top,_rgba(99,102,241,0.08),transparent_60%)] text-slate-900 transition-colors dark:bg-slate-950 dark:bg-none dark:text-slate-100">
        {/* Top Navigation */}
        <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/85 backdrop-blur-md dark:border-slate-800 dark:bg-slate-950/85">
          <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3">
            <div className="flex items-center gap-3">
              {config.has_logo && (
                <img
                  src={`/api/brand/logo-file?v=${logoVersion}`}
                  alt="Logo"
                  className="h-10 w-10 rounded-full bg-white object-contain p-0.5 shadow-xs ring-1 ring-slate-200/80 dark:bg-slate-900 dark:ring-slate-700"
                />
              )}
              <div>
                <div className="text-base font-extrabold tracking-tight text-slate-900 dark:text-white">
                  Okul Reels Stüdyosu
                </div>
                <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
                  {config.okul_adi}
                </div>
              </div>
            </div>

            {/* Clean Light-First Segmented Navigation */}
            <nav className="flex items-center gap-1 rounded-xl border border-slate-200/80 bg-slate-100/90 p-1 dark:border-slate-800 dark:bg-slate-900">
              {[
                { id: 'studio', label: '✨ Stüdyo' },
                { id: 'outputs', label: `🎬 Çıktılar (${outputs.length})` },
                { id: 'brand', label: '🏫 Okul & Müzikler' },
              ].map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setActiveTab(t.id as TopTab)}
                  className={`rounded-lg px-3.5 py-1.5 text-xs font-bold transition ${
                    activeTab === t.id
                      ? 'bg-white text-indigo-700 shadow-sm ring-1 ring-slate-200/80 dark:bg-indigo-600 dark:text-white dark:ring-0'
                      : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </nav>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setUpdateModalOpen(true)}
                className={`flex items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-semibold shadow-xs transition ${
                  updateInfo?.has_update
                    ? 'border-emerald-300 bg-emerald-50 text-emerald-700 hover:bg-emerald-100 dark:border-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300'
                    : 'border-slate-200 bg-white text-slate-600 hover:border-indigo-300 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300'
                }`}
                title="GitHub Güncellemeleri"
              >
                <RefreshCw size={14} className={updateInfo?.has_update ? 'animate-spin' : ''} />
                <span>
                  {updateInfo?.has_update
                    ? `Güncelleme: v${updateInfo.latest_version}`
                    : `v${updateInfo?.current_version || '1.0.0'}`}
                </span>
              </button>

              <button
                type="button"
                onClick={() => setDark((d) => !d)}
                className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-600 shadow-xs transition hover:border-indigo-300 hover:text-indigo-600 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
                title="Tema Değiştir"
              >
                {dark ? <Sun size={15} /> : <Moon size={15} />}
                <span className="hidden sm:inline">{dark ? 'Açık Mod' : 'Koyu Mod'}</span>
              </button>
            </div>
          </div>
        </header>

        <main className="mx-auto max-w-7xl px-4 py-6">
          {activeTab === 'studio' && (
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
              {/* LEFT COLUMN: Media + Autonomous Controls + Collapsible Advanced */}
              <div className="space-y-5 lg:col-span-7">
                {/* 1. Media Pool */}
                <section className={`p-5 ${cardCls}`}>
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <h2 className="text-sm font-extrabold text-slate-900 dark:text-white">
                        1. Video ve Fotoğraflar ({activeItems.length}/{selections.length} seçili)
                      </h2>
                      <p className="text-xs text-slate-500 dark:text-slate-400">
                        Sürükle-bırak ile yeni dosya ekleyin veya kartları sürükleyerek sıralayın.
                      </p>
                    </div>
                    <div className="flex gap-2">
                      <button
                        type="button"
                        onClick={() => {
                          const allIncluded = selections.every((s) => s.included);
                          setSelections((prev) =>
                            prev.map((s) => ({ ...s, included: !allIncluded }))
                          );
                        }}
                        className="rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-xs transition hover:border-indigo-300 hover:bg-indigo-50/40 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                      >
                        {selections.every((s) => s.included) ? 'Hiçbirini Seçme' : 'Tümünü Seç'}
                      </button>
                      <button
                        type="button"
                        onClick={loadAll}
                        className="flex items-center gap-1 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-xs transition hover:border-indigo-300 hover:bg-indigo-50/40 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                      >
                        <RefreshCw size={12} /> Yenile
                      </button>
                    </div>
                  </div>

                  {/* Inviting Light Dropzone */}
                  <label
                    onDragOver={(e) => e.preventDefault()}
                    onDrop={(e) => {
                      e.preventDefault();
                      handleUploadMedia(e.dataTransfer.files);
                    }}
                    className="mb-3.5 flex cursor-pointer items-center justify-center gap-2 rounded-xl border-2 border-dashed border-indigo-300 bg-indigo-50/60 py-3.5 text-xs font-bold text-indigo-700 transition hover:border-indigo-400 hover:bg-indigo-50 dark:border-indigo-500/40 dark:bg-indigo-950/25 dark:text-indigo-300"
                  >
                    <Upload size={16} />
                    {uploadingMedia
                      ? 'Dosyalar yükleniyor...'
                      : 'Bilgisayardan video/fotoğraf sürükleyin veya seçin'}
                    <input
                      type="file"
                      multiple
                      accept="video/*,image/*"
                      className="hidden"
                      onChange={(e) => handleUploadMedia(e.target.files)}
                    />
                  </label>

                  {/* Media Cards */}
                  <div className="max-h-72 space-y-2 overflow-y-auto pr-1">
                    {selections.map((sel, idx) => {
                      const meta = mediaMap.get(sel.filename);
                      if (!meta) return null;
                      return (
                        <div
                          key={sel.filename}
                          draggable
                          onDragStart={() => setDragIdx(idx)}
                          onDragOver={(e) => e.preventDefault()}
                          onDrop={() => handleDropReorder(idx)}
                          className={`rounded-xl border p-2.5 transition ${
                            sel.included
                              ? 'border-slate-200 bg-white hover:border-indigo-300 hover:shadow-xs dark:border-slate-700/80 dark:bg-slate-950/60'
                              : 'border-dashed border-slate-200 bg-slate-50/80 opacity-55 dark:border-slate-800 dark:bg-slate-950/20'
                          }`}
                        >
                          <div className="flex items-center gap-2.5">
                            <span className="cursor-grab text-xs font-bold text-slate-400">
                              {idx + 1}.
                            </span>
                            {meta.thumb_url && (
                              <img
                                src={meta.thumb_url}
                                alt=""
                                className="h-12 w-9 rounded-lg object-cover ring-1 ring-slate-200/80 dark:ring-slate-700"
                              />
                            )}
                            <div className="min-w-0 flex-1">
                              <div className="truncate text-xs font-bold text-slate-800 dark:text-slate-100">
                                {sel.filename}
                              </div>
                              <div className="mt-0.5 flex items-center gap-2 text-[11px] text-slate-500 dark:text-slate-400">
                                <span
                                  className={`rounded-md border px-1.5 py-0.5 text-[10px] font-bold ${
                                    meta.type === 'video'
                                      ? 'border-sky-200 bg-sky-50 text-sky-700 dark:border-sky-800 dark:bg-sky-900/50 dark:text-sky-300'
                                      : 'border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-800 dark:bg-amber-900/50 dark:text-amber-300'
                                  }`}
                                >
                                  {meta.type === 'video' ? 'VİDEO' : 'FOTO'}
                                </span>
                                <span>
                                  {meta.type === 'video' ? `${meta.duration}s` : 'Ken Burns'} •{' '}
                                  {meta.width}×{meta.height}
                                </span>
                              </div>
                            </div>

                            <div className="flex items-center gap-1">
                              <button
                                type="button"
                                onClick={() => moveItem(idx, -1)}
                                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800 dark:text-slate-400 dark:hover:bg-slate-800"
                                title="Yukarı Taşı"
                              >
                                <ArrowUp size={13} />
                              </button>
                              <button
                                type="button"
                                onClick={() => moveItem(idx, 1)}
                                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800 dark:text-slate-400 dark:hover:bg-slate-800"
                                title="Aşağı Taşı"
                              >
                                <ArrowDown size={13} />
                              </button>
                              <button
                                type="button"
                                onClick={() =>
                                  setEditingClip(editingClip === sel.filename ? null : sel.filename)
                                }
                                className={`rounded-lg p-1.5 ${
                                  sel.start_sec || sel.duration
                                    ? 'bg-amber-50 text-amber-600 dark:bg-amber-950 dark:text-amber-400'
                                    : 'text-slate-500 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800'
                                }`}
                                title="Klip İnce Ayarı (Başlangıç / Süre)"
                              >
                                <Clock size={13} />
                              </button>
                              <button
                                type="button"
                                onClick={() =>
                                  setSelections((prev) =>
                                    prev.map((p) =>
                                      p.filename === sel.filename
                                        ? { ...p, included: !p.included }
                                        : p
                                    )
                                  )
                                }
                                className="rounded-lg p-1.5 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                                title={sel.included ? 'Hariç Bırak' : 'Dahil Et'}
                              >
                                {sel.included ? <Eye size={13} /> : <EyeOff size={13} />}
                              </button>
                              <button
                                type="button"
                                onClick={async () => {
                                  if (!confirm(`"${sel.filename}" girdi klasöründen silinsin mi?`))
                                    return;
                                  await fetch(`/api/media/${encodeURIComponent(sel.filename)}`, {
                                    method: 'DELETE',
                                  });
                                  await loadAll();
                                }}
                                className="rounded-lg p-1.5 text-rose-500 hover:bg-rose-50 dark:text-rose-400 dark:hover:bg-rose-950/60"
                                title="Dosyayı Sil"
                              >
                                <Trash2 size={13} />
                              </button>
                            </div>
                          </div>

                          {/* Optional Per-Clip Manual Trim Popover */}
                          {editingClip === sel.filename && (
                            <div className="mt-2.5 flex flex-wrap items-center gap-2.5 border-t border-slate-100 pt-2.5 text-[11px] text-slate-600 dark:border-slate-800 dark:text-slate-300">
                              {meta.type === 'video' && (
                                <label className="flex items-center gap-1.5 font-medium">
                                  Başlangıç (sn):
                                  <input
                                    type="number"
                                    step="0.5"
                                    min={0}
                                    placeholder="oto"
                                    value={sel.start_sec || ''}
                                    onChange={(e) =>
                                      setSelections((prev) =>
                                        prev.map((p) =>
                                          p.filename === sel.filename
                                            ? { ...p, start_sec: e.target.value }
                                            : p
                                        )
                                      )
                                    }
                                    className="w-16 rounded-lg border border-slate-200 bg-white px-2 py-1 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                                  />
                                </label>
                              )}
                              <label className="flex items-center gap-1.5 font-medium">
                                Süre (sn):
                                <input
                                  type="number"
                                  step="0.5"
                                  min={1}
                                  placeholder="oto"
                                  value={sel.duration || ''}
                                  onChange={(e) =>
                                    setSelections((prev) =>
                                      prev.map((p) =>
                                        p.filename === sel.filename
                                          ? { ...p, duration: e.target.value }
                                          : p
                                      )
                                    )
                                  }
                                  className="w-16 rounded-lg border border-slate-200 bg-white px-2 py-1 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                                />
                              </label>
                              <button
                                type="button"
                                onClick={() =>
                                  setSelections((prev) =>
                                    prev.map((p) =>
                                      p.filename === sel.filename
                                        ? { ...p, start_sec: undefined, duration: undefined }
                                        : p
                                    )
                                  )
                                }
                                className="font-semibold text-indigo-600 hover:underline dark:text-indigo-400"
                              >
                                Otomatiğe Sıfırla
                              </button>
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                </section>

                {/* 2. Autonomous Simple Form */}
                <section className={`space-y-4 p-5 ${cardCls}`}>
                  <h2 className="text-sm font-extrabold text-slate-900 dark:text-white">
                    2. Başlık ve Otonom Üretim
                  </h2>

                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div>
                      <label className="mb-1.5 block text-xs font-semibold text-slate-600 dark:text-slate-400">
                        Ana Başlık (Büyük Yazı)
                      </label>
                      <input
                        value={baslik}
                        onChange={(e) => setBaslik(e.target.value)}
                        placeholder="Örn. Pergel Robot Çalışmaları"
                        className={`${inputCls} font-semibold`}
                      />
                    </div>
                    <div>
                      <label className="mb-1.5 block text-xs font-semibold text-slate-600 dark:text-slate-400">
                        Alt Başlık / Sınıf (Kırmızı Rozet)
                      </label>
                      <input
                        value={altBaslik}
                        onChange={(e) => setAltBaslik(e.target.value)}
                        placeholder="Örn. 5. Sınıflar Robotik ve STEM"
                        className={inputCls}
                      />
                    </div>
                  </div>

                  {/* Luminous Autonomous Decision Summary Pill */}
                  {plan && (
                    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-indigo-200/80 bg-gradient-to-r from-indigo-50/90 via-sky-50/70 to-amber-50/70 px-3.5 py-2.5 text-xs text-slate-800 dark:border-indigo-500/30 dark:bg-indigo-950/30 dark:bg-none dark:text-indigo-200">
                      <Sparkles size={15} className="shrink-0 text-amber-500" />
                      <span className="leading-relaxed">
                        <strong className="text-indigo-700 dark:text-indigo-300">
                          Otonom Plan:
                        </strong>{' '}
                        <span className="rounded-md bg-white/80 px-1.5 py-0.5 font-semibold shadow-2xs dark:bg-slate-900">
                          {plan.target_duration} sn kolaj (+3 sn kapanış)
                        </span>{' '}
                        •{' '}
                        <span className="rounded-md bg-white/80 px-1.5 py-0.5 font-semibold shadow-2xs dark:bg-slate-900">
                          {plan.preset_name} geçiş ({plan.transition_dur}s)
                        </span>{' '}
                        •{' '}
                        {plan.music_file ? (
                          <span className="rounded-md bg-white/80 px-1.5 py-0.5 font-semibold shadow-2xs dark:bg-slate-900">
                            {plan.music_file} ({plan.music_bpm} BPM, {plan.music_start_sec}s)
                          </span>
                        ) : (
                          <strong>Müziksiz</strong>
                        )}
                      </span>
                    </div>
                  )}

                  {/* Primary Render Buttons */}
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <button
                      type="button"
                      disabled={job?.status === 'running'}
                      onClick={() => startRender(false)}
                      className="flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-600 to-blue-600 px-4 py-3 text-sm font-bold text-white shadow-lg shadow-indigo-600/25 transition hover:from-indigo-500 hover:to-blue-500 disabled:opacity-50"
                    >
                      <Film size={17} /> Full HD Reels Üret (1080p)
                    </button>
                    <button
                      type="button"
                      disabled={job?.status === 'running'}
                      onClick={() => startRender(true)}
                      className="flex items-center justify-center gap-2 rounded-xl border border-amber-300/90 bg-amber-50 px-4 py-3 text-sm font-bold text-amber-800 shadow-xs transition hover:bg-amber-100/80 disabled:opacity-50 dark:border-amber-600/60 dark:bg-amber-600/15 dark:text-amber-300"
                    >
                      <Zap size={17} /> Hızlı Taslak Önizle (360p)
                    </button>
                  </div>
                </section>

                {/* 3. Collapsible Advanced Settings Drawer */}
                <section className={cardCls}>
                  <button
                    type="button"
                    onClick={() => setShowAdvanced((s) => !s)}
                    className="flex w-full items-center justify-between px-5 py-4 text-left text-sm font-bold text-slate-800 transition hover:text-indigo-700 dark:text-slate-100 dark:hover:text-indigo-300"
                  >
                    <span className="flex items-center gap-2">
                      <Settings2 size={16} className="text-indigo-600 dark:text-indigo-400" />
                      Gelişmiş Ayarlar (İsteğe Bağlı Özelleştirme)
                    </span>
                    {showAdvanced ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                  </button>

                  {showAdvanced && (
                    <div className="space-y-5 border-t border-slate-100 px-5 py-4 text-xs dark:border-slate-800">
                      {/* A. Presets */}
                      <div className="space-y-2 rounded-xl border border-slate-200/80 bg-slate-50/60 p-3.5 dark:border-slate-800 dark:bg-slate-950/40">
                        <div className="font-bold text-slate-700 dark:text-slate-300">
                          Kayıtlı Şablonlar (Presetler)
                        </div>
                        <div className="flex flex-wrap gap-2">
                          <input
                            value={presetName}
                            onChange={(e) => setPresetName(e.target.value)}
                            placeholder="Şablon adı (ör. 5. Sınıf STEM)"
                            className="flex-1 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-slate-900 outline-none focus:border-indigo-500 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                          />
                          <button
                            type="button"
                            onClick={saveCurrentPreset}
                            className="flex items-center gap-1 rounded-xl bg-emerald-600 px-3.5 py-1.5 font-semibold text-white shadow-xs hover:bg-emerald-500"
                          >
                            <Save size={13} /> Kaydet
                          </button>
                        </div>
                        {presets.length > 0 && (
                          <div className="flex flex-wrap gap-1.5 pt-1">
                            {presets.map((p) => (
                              <div
                                key={p.id}
                                className="flex items-center gap-1.5 rounded-full border border-indigo-200 bg-white px-3 py-1 shadow-2xs dark:border-slate-700 dark:bg-slate-900"
                              >
                                <button
                                  type="button"
                                  onClick={() => applyPreset(p)}
                                  className="font-semibold text-indigo-700 hover:underline dark:text-indigo-300"
                                >
                                  {p.name}
                                </button>
                                <button
                                  type="button"
                                  onClick={async () => {
                                    const r = await fetch(`/api/presets/${p.id}`, {
                                      method: 'DELETE',
                                    });
                                    setPresets(await r.json());
                                  }}
                                  className="font-bold text-rose-500 hover:text-rose-700"
                                >
                                  ×
                                </button>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>

                      {/* B. Duration, Framing & Photo Motion */}
                      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                        <div className="space-y-2.5 rounded-xl border border-slate-200/80 bg-slate-50/60 p-3.5 dark:border-slate-800 dark:bg-slate-950/40">
                          <div className="flex items-center justify-between font-bold text-slate-700 dark:text-slate-300">
                            <span>Kolaj Süresi</span>
                            <div className="flex gap-1 rounded-lg bg-slate-200/70 p-0.5 dark:bg-slate-800">
                              <button
                                type="button"
                                onClick={() => setSureMode('auto')}
                                className={`rounded-md px-2 py-0.5 font-semibold transition ${
                                  sureMode === 'auto'
                                    ? 'bg-white text-indigo-700 shadow-2xs dark:bg-indigo-600 dark:text-white'
                                    : 'text-slate-600 dark:text-slate-300'
                                }`}
                              >
                                Otomatik
                              </button>
                              <button
                                type="button"
                                onClick={() => setSureMode('manual')}
                                className={`rounded-md px-2 py-0.5 font-semibold transition ${
                                  sureMode === 'manual'
                                    ? 'bg-white text-indigo-700 shadow-2xs dark:bg-indigo-600 dark:text-white'
                                    : 'text-slate-600 dark:text-slate-300'
                                }`}
                              >
                                Manuel
                              </button>
                            </div>
                          </div>
                          {sureMode === 'manual' ? (
                            <div>
                              <div className="mb-1 flex justify-between text-slate-600 dark:text-slate-400">
                                <span className="font-semibold">{manualSure} saniye</span>
                                <button
                                  type="button"
                                  onClick={() =>
                                    setManualSure(Math.max(10, Math.round(activeItems.length * 1.8)))
                                  }
                                  className="font-semibold text-indigo-600 hover:underline dark:text-indigo-400"
                                >
                                  Tüm medyaları sığdır
                                </button>
                              </div>
                              <input
                                type="range"
                                min={8}
                                max={120}
                                value={manualSure}
                                onChange={(e) => setManualSure(Number(e.target.value))}
                                className="w-full accent-indigo-600"
                              />
                            </div>
                          ) : (
                            <div className="text-slate-500 dark:text-slate-400">
                              Seçili {activeItems.length} dosyaya göre otomatik (~
                              {plan?.auto_duration || 20} sn)
                            </div>
                          )}
                        </div>

                        <div className="space-y-2.5 rounded-xl border border-slate-200/80 bg-slate-50/60 p-3.5 dark:border-slate-800 dark:bg-slate-950/40">
                          <div className="font-bold text-slate-700 dark:text-slate-300">
                            9:16 Kadraj & Fotoğraf Hareketi
                          </div>
                          <div className="grid grid-cols-2 gap-1.5">
                            <button
                              type="button"
                              onClick={() => setMod('kirp')}
                              className={`rounded-lg py-1.5 font-semibold transition ${
                                mod === 'kirp' ? pillActive : pillIdle
                              }`}
                            >
                              Akıllı Yüz Kırpma
                            </button>
                            <button
                              type="button"
                              onClick={() => setMod('cerceve')}
                              className={`rounded-lg py-1.5 font-semibold transition ${
                                mod === 'cerceve' ? pillActive : pillIdle
                              }`}
                            >
                              Bulanık Çerçeve
                            </button>
                          </div>
                          <select
                            value={fotoHareket}
                            onChange={(e) =>
                              setFotoHareket(e.target.value as typeof fotoHareket)
                            }
                            className="w-full rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                          >
                            <option value="karisik">Fotoğraflar: 4 Yönlü Karışık (Önerilen)</option>
                            <option value="yakinlas">Fotoğraflar: Sadece Yakınlaş</option>
                            <option value="uzaklas">Fotoğraflar: Sadece Uzaklaş</option>
                            <option value="sabit">Fotoğraflar: Sabit</option>
                          </select>
                        </div>
                      </div>

                      {/* C. Transitions */}
                      <div className="space-y-2.5 rounded-xl border border-slate-200/80 bg-slate-50/60 p-3.5 dark:border-slate-800 dark:bg-slate-950/40">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-bold text-slate-700 dark:text-slate-300">
                            Geçiş Efektleri
                          </span>
                          <div className="flex items-center gap-2">
                            <select
                              value={gecisPaketi}
                              onChange={(e) => setGecisPaketi(e.target.value)}
                              className="rounded-xl border border-slate-200 bg-white px-2.5 py-1 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                            >
                              <option value="otomatik">Otomatik (Konuya Göre)</option>
                              <option value="dinamik">Dinamik (0.24s - STEM/Spor)</option>
                              <option value="modern">Modern (0.30s - Genel)</option>
                              <option value="eglenceli">Eğlenceli (0.30s - Şenlik)</option>
                              <option value="sinematik">Sinematik (0.48s - Tören)</option>
                            </select>
                            <input
                              type="number"
                              step="0.05"
                              min={0.15}
                              max={0.8}
                              placeholder="Süre (oto)"
                              value={gecisSuresi}
                              onChange={(e) => setGecisSuresi(e.target.value)}
                              className="w-24 rounded-xl border border-slate-200 bg-white px-2.5 py-1 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                            />
                          </div>
                        </div>
                        <div className="text-[11px] text-slate-500 dark:text-slate-400">
                          Özel efekt seçimi (boş bırakırsanız paket efektleri kullanılır):
                        </div>
                        <div className="flex flex-wrap gap-1.5">
                          {(config.all_xfade_effects || []).map((fx) => {
                            const active = ozelGecisler.includes(fx);
                            return (
                              <button
                                key={fx}
                                type="button"
                                onClick={() =>
                                  setOzelGecisler((prev) =>
                                    prev.includes(fx) ? prev.filter((x) => x !== fx) : [...prev, fx]
                                  )
                                }
                                className={`rounded-full px-2.5 py-1 text-[11px] font-semibold transition ${
                                  active ? pillActive : pillIdle
                                }`}
                              >
                                {fx}
                              </button>
                            );
                          })}
                        </div>
                      </div>

                      {/* D. Music, Ambient Audio & Quality */}
                      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                        <div className="space-y-2.5 rounded-xl border border-slate-200/80 bg-slate-50/60 p-3.5 dark:border-slate-800 dark:bg-slate-950/40">
                          <div className="font-bold text-slate-700 dark:text-slate-300">
                            Müzik & Sınıf Ortam Sesi
                          </div>
                          <div className="grid grid-cols-3 gap-1.5">
                            {[
                              { id: 'otomatik', label: 'Otomatik' },
                              { id: 'secili', label: 'Katalogdan' },
                              { id: 'muziksiz', label: 'Müziksiz' },
                            ].map((m) => (
                              <button
                                key={m.id}
                                type="button"
                                onClick={() => setMuzikModu(m.id as typeof muzikModu)}
                                className={`rounded-lg py-1.5 font-semibold transition ${
                                  muzikModu === m.id ? pillActive : pillIdle
                                }`}
                              >
                                {m.label}
                              </button>
                            ))}
                          </div>
                          {muzikModu === 'secili' && (
                            <select
                              value={muzikDosya}
                              onChange={(e) => setMuzikDosya(e.target.value)}
                              className="w-full rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                            >
                              {musicList.map((m) => (
                                <option key={m.dosya} value={m.dosya}>
                                  {m.dosya} ({m.bpm} BPM)
                                </option>
                              ))}
                            </select>
                          )}
                          {muzikModu !== 'muziksiz' && (
                            <div className="flex items-center justify-between gap-2">
                              <span className="font-medium text-slate-600 dark:text-slate-400">
                                Başlangıç:
                              </span>
                              <div className="flex items-center gap-1 rounded-lg bg-slate-200/70 p-0.5 dark:bg-slate-800">
                                <button
                                  type="button"
                                  onClick={() => setMuzikBaslangicMode('auto')}
                                  className={`rounded-md px-2 py-0.5 font-semibold ${
                                    muzikBaslangicMode === 'auto'
                                      ? 'bg-white text-indigo-700 shadow-2xs dark:bg-indigo-600 dark:text-white'
                                      : 'text-slate-600 dark:text-slate-300'
                                  }`}
                                >
                                  En Enerjik
                                </button>
                                <button
                                  type="button"
                                  onClick={() => setMuzikBaslangicMode('manual')}
                                  className={`rounded-md px-2 py-0.5 font-semibold ${
                                    muzikBaslangicMode === 'manual'
                                      ? 'bg-white text-indigo-700 shadow-2xs dark:bg-indigo-600 dark:text-white'
                                      : 'text-slate-600 dark:text-slate-300'
                                  }`}
                                >
                                  Manuel
                                </button>
                                {muzikBaslangicMode === 'manual' && (
                                  <input
                                    type="number"
                                    min={0}
                                    value={manualMuzikBaslangic}
                                    onChange={(e) =>
                                      setManualMuzikBaslangic(Number(e.target.value))
                                    }
                                    className="w-14 rounded-md border border-slate-200 bg-white px-1.5 py-0.5 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                                  />
                                )}
                              </div>
                            </div>
                          )}
                          <div>
                            <div className="mb-1 flex justify-between text-slate-600 dark:text-slate-400">
                              <span>Sınıf Ortam Sesi (Alkış / Konuşma)</span>
                              <span className="font-semibold">%{ortamSesi}</span>
                            </div>
                            <input
                              type="range"
                              min={0}
                              max={100}
                              value={ortamSesi}
                              onChange={(e) => setOrtamSesi(Number(e.target.value))}
                              className="w-full accent-indigo-600"
                            />
                          </div>
                        </div>

                        <div className="space-y-2.5 rounded-xl border border-slate-200/80 bg-slate-50/60 p-3.5 dark:border-slate-800 dark:bg-slate-950/40">
                          <div className="font-bold text-slate-700 dark:text-slate-300">
                            Görüntü, Grafik & Çıktı
                          </div>
                          <div className="grid grid-cols-2 gap-1.5 text-[11px] font-medium text-slate-700 dark:text-slate-300">
                            <label className="flex items-center gap-1.5">
                              <input
                                type="checkbox"
                                className="accent-indigo-600"
                                checked={stabilize}
                                onChange={(e) => setStabilize(e.target.checked)}
                              />
                              Sarsıntı Giderme (VidStab)
                            </label>
                            <label className="flex items-center gap-1.5">
                              <input
                                type="checkbox"
                                className="accent-indigo-600"
                                checked={hizliGrafik}
                                onChange={(e) => setHizliGrafik(e.target.checked)}
                              />
                              Hızlı Grafik (Remotion yok)
                            </label>
                            <label className="flex items-center gap-1.5">
                              <input
                                type="checkbox"
                                className="accent-indigo-600"
                                checked={renkIyilestirme}
                                onChange={(e) => setRenkIyilestirme(e.target.checked)}
                              />
                              Otomatik Renk & Vinyet
                            </label>
                            <label className="flex items-center gap-1.5">
                              <input
                                type="checkbox"
                                className="accent-indigo-600"
                                checked={ilerlemeCubugu}
                                onChange={(e) => setIlerlemeCubugu(e.target.checked)}
                              />
                              Alt İlerleme Çubuğu
                            </label>
                          </div>
                          {config.has_lut && (
                            <label className="flex items-center gap-1.5 text-[11px] font-medium text-slate-700 dark:text-slate-300">
                              <input
                                type="checkbox"
                                className="accent-indigo-600"
                                checked={lutAktif}
                                onChange={(e) => setLutAktif(e.target.checked)}
                              />
                              Özel .cube LUT Kullan
                            </label>
                          )}
                          <div className="grid grid-cols-2 gap-2 pt-1">
                            <select
                              value={kalite}
                              onChange={(e) => setKalite(e.target.value as typeof kalite)}
                              className="rounded-xl border border-slate-200 bg-white px-2 py-1.5 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                            >
                              <option value="yuksek">Kalite: Yüksek (CRF 18)</option>
                              <option value="dengeli">Kalite: Dengeli (CRF 21)</option>
                              <option value="taslak">Kalite: Hızlı (CRF 24)</option>
                            </select>
                            <input
                              value={ciktiAdi}
                              onChange={(e) => setCiktiAdi(e.target.value)}
                              placeholder="Özel dosya adı (oto)"
                              className="rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                            />
                          </div>
                          <input
                            value={konu}
                            onChange={(e) => setKonu(e.target.value)}
                            placeholder="Konu ipucu (otomatik müzik/etiket için opsiyonel)"
                            className="w-full rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                          />
                        </div>
                      </div>
                    </div>
                  )}
                </section>
              </div>

              {/* RIGHT COLUMN: Sticky 9:16 Live Preview + Render Monitor + Result */}
              <div className="space-y-5 lg:col-span-5">
                <div className={`sticky top-20 space-y-5 p-5 ${cardCls}`}>
                  <PhonePreview
                    config={config}
                    baslik={baslik}
                    altBaslik={altBaslik}
                    mod={mod}
                    ilerlemeCubugu={ilerlemeCubugu}
                    plan={plan}
                    logoVersion={logoVersion}
                  />

                  {/* Live Render Monitor */}
                  {job && (
                    <div className="space-y-2.5 rounded-xl border border-indigo-200/80 bg-indigo-50/40 p-3.5 text-xs dark:border-slate-700/70 dark:bg-slate-950/70">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-slate-900 dark:text-white">
                          {job.status === 'running'
                            ? `${job.is_draft ? '⚡ Taslak' : '🎬 Full HD'} Üretiliyor...`
                            : job.status === 'completed'
                            ? '✅ Tamamlandı!'
                            : job.status === 'cancelled'
                            ? '⛔ İptal Edildi'
                            : '❌ Hata Oluştu'}
                        </span>
                        <span className="font-semibold text-slate-500 dark:text-slate-400">
                          %{job.percent} • {job.elapsed_sec}s
                        </span>
                      </div>

                      <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                        <div
                          className={`h-full transition-all duration-300 ${
                            job.status === 'failed'
                              ? 'bg-rose-500'
                              : job.status === 'completed'
                              ? 'bg-emerald-500'
                              : 'bg-indigo-600'
                          }`}
                          style={{ width: `${job.percent}%` }}
                        />
                      </div>

                      <div className="flex items-center justify-between gap-2">
                        <span className="truncate font-medium text-slate-700 dark:text-slate-300">
                          {job.message}
                        </span>
                        <div className="flex shrink-0 gap-2">
                          <button
                            type="button"
                            onClick={() => setShowLogs((l) => !l)}
                            className="font-semibold text-indigo-600 hover:underline dark:text-indigo-400"
                          >
                            {showLogs ? 'Log Gizle' : 'Loglar'}
                          </button>
                          {job.status === 'running' && (
                            <button
                              type="button"
                              onClick={() =>
                                fetch(`/api/jobs/${job.job_id}/cancel`, { method: 'POST' })
                              }
                              className="flex items-center gap-1 rounded-lg bg-rose-600 px-2.5 py-0.5 font-semibold text-white"
                            >
                              <Square size={10} /> İptal
                            </button>
                          )}
                        </div>
                      </div>

                      {showLogs && (
                        <pre className="max-h-36 overflow-y-auto rounded-lg border border-slate-200 bg-white p-2 text-[10px] text-slate-700 dark:border-slate-800 dark:bg-black/60 dark:text-slate-300">
                          {job.logs.join('\n')}
                        </pre>
                      )}
                    </div>
                  )}

                  {/* Completed Output Player + 3s Swap + Captions */}
                  {completedFile && (
                    <div className="space-y-3 rounded-xl border border-emerald-200 bg-emerald-50/50 p-4 text-xs dark:border-emerald-700/50 dark:bg-emerald-950/20">
                      <div className="font-bold text-emerald-800 dark:text-emerald-300">
                        Paylaşıma Hazır: {completedFile}
                      </div>
                      <video
                        key={completedFile}
                        src={`/api/outputs/file/${completedFile}`}
                        controls
                        className="mx-auto max-h-80 rounded-xl bg-black shadow-lg"
                      />
                      <div className="flex flex-wrap gap-2">
                        <a
                          href={`/api/outputs/file/${completedFile}`}
                          download={completedFile}
                          className="flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-1.5 font-semibold text-white shadow-xs hover:bg-emerald-500"
                        >
                          <Download size={13} /> İndir
                        </a>
                        <button
                          type="button"
                          onClick={() => fetch('/api/outputs/open-folder', { method: 'POST' })}
                          className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3.5 py-1.5 font-semibold text-slate-700 shadow-xs hover:border-indigo-300 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                        >
                          <FolderOpen size={13} /> Klasörde Aç
                        </button>
                      </div>

                      {/* 3s Quick Music Swap */}
                      <div className="flex items-center gap-2 border-t border-emerald-200/70 pt-2.5 dark:border-emerald-900/40">
                        <Music size={14} className="shrink-0 text-amber-600 dark:text-amber-400" />
                        <select
                          value={quickSwapMusic}
                          onChange={(e) => setQuickSwapMusic(e.target.value)}
                          className="min-w-0 flex-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                        >
                          {musicList.map((m) => (
                            <option key={m.dosya} value={m.dosya}>
                              {m.dosya} ({m.bpm} BPM)
                            </option>
                          ))}
                        </select>
                        <button
                          type="button"
                          disabled={quickSwapping}
                          onClick={handleQuickSwap}
                          className="shrink-0 rounded-lg bg-amber-600 px-3 py-1 font-semibold text-white hover:bg-amber-500"
                        >
                          {quickSwapping ? '...' : '3sn Değiştir'}
                        </button>
                      </div>

                      {/* Instagram Captions */}
                      {captions && (
                        <div className="space-y-2 border-t border-emerald-200/70 pt-2.5 dark:border-emerald-900/40">
                          <div className="flex items-center justify-between">
                            <div className="flex gap-1 rounded-lg bg-white p-0.5 shadow-2xs ring-1 ring-slate-200/80 dark:bg-slate-900 dark:ring-slate-800">
                              {(['samimi', 'kurumsal', 'kisa'] as const).map((t) => (
                                <button
                                  key={t}
                                  type="button"
                                  onClick={() => setCaptionTone(t)}
                                  className={`rounded-md px-2.5 py-1 font-semibold ${
                                    captionTone === t
                                      ? 'bg-indigo-600 text-white'
                                      : 'text-slate-600 hover:text-slate-900 dark:text-slate-300'
                                  }`}
                                >
                                  {t === 'kisa' ? 'Kısa' : t === 'samimi' ? 'Samimi' : 'Kurumsal'}
                                </button>
                              ))}
                            </div>
                            <button
                              type="button"
                              onClick={() => {
                                navigator.clipboard.writeText(captions[captionTone]);
                                setCopiedCaption(true);
                                setTimeout(() => setCopiedCaption(false), 1800);
                              }}
                              className="flex items-center gap-1 rounded-lg bg-indigo-600 px-3 py-1.5 font-semibold text-white hover:bg-indigo-500"
                            >
                              <Copy size={11} /> {copiedCaption ? 'Kopyalandı!' : 'Metni Kopyala'}
                            </button>
                          </div>
                          <textarea
                            readOnly
                            rows={5}
                            value={captions[captionTone]}
                            className="w-full rounded-xl border border-slate-200 bg-white p-2.5 text-[11px] leading-relaxed text-slate-800 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200"
                          />
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}

          {activeTab === 'outputs' && (
            <OutputsTab outputs={outputs} musicList={musicList} onRefresh={loadAll} />
          )}

          {activeTab === 'brand' && (
            <BrandMusicTab
              config={config}
              musicList={musicList}
              logoVersion={logoVersion}
              onConfigSaved={(updated) => setConfig(updated)}
              onLogoUploaded={() => {
                setLogoVersion((v) => v + 1);
                loadAll();
              }}
              onMusicRefresh={loadAll}
            />
          )}
        </main>

        {/* GitHub Auto-Update Modal */}
        {updateModalOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4 backdrop-blur-xs">
            <div className="w-full max-w-md space-y-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-2xl dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between">
                <h3 className="text-base font-extrabold text-slate-900 dark:text-white">
                  GitHub Otomatik Güncelleme
                </h3>
                <button
                  type="button"
                  onClick={() => setUpdateModalOpen(false)}
                  className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
                >
                  <X size={16} />
                </button>
              </div>

              <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs dark:border-slate-800 dark:bg-slate-950">
                <div>
                  Mevcut Sürüm:{' '}
                  <strong className="text-indigo-600 dark:text-indigo-400">
                    v{updateInfo?.current_version || '1.0.0'}
                  </strong>
                </div>
                {updateInfo?.configured && !updateInfo.error && (
                  <div className="mt-1">
                    {updateInfo.has_update ? (
                      <span className="font-bold text-emerald-600 dark:text-emerald-400">
                        Yeni sürüm mevcut: v{updateInfo.latest_version} ({updateInfo.asset_size_mb} MB)
                      </span>
                    ) : (
                      <span className="text-slate-600 dark:text-slate-400">
                        Programınız güncel (En son: v{updateInfo.latest_version || updateInfo.current_version}).
                      </span>
                    )}
                  </div>
                )}
                {updateInfo?.error && (
                  <div className="mt-1 text-rose-600 dark:text-rose-400">{updateInfo.error}</div>
                )}
              </div>

              <div className="space-y-1.5 text-xs">
                <label className="block font-semibold text-slate-700 dark:text-slate-300">
                  GitHub Deposu (kullanici/repo)
                </label>
                <div className="flex gap-2">
                  <input
                    value={repoInput}
                    onChange={(e) => setRepoInput(e.target.value)}
                    placeholder="ör. bahrialp/okul-reels-studyosu"
                    className={inputCls}
                  />
                  <button
                    type="button"
                    disabled={checkingUpdate}
                    onClick={async () => {
                      setCheckingUpdate(true);
                      try {
                        const r = await fetch('/api/update/config', {
                          method: 'POST',
                          headers: { 'Content-Type': 'application/json' },
                          body: JSON.stringify({ github_repo: repoInput }),
                        });
                        setUpdateInfo(await r.json());
                      } finally {
                        setCheckingUpdate(false);
                      }
                    }}
                    className="shrink-0 rounded-xl bg-indigo-600 px-3.5 py-2 font-semibold text-white hover:bg-indigo-500 disabled:opacity-50"
                  >
                    {checkingUpdate ? '...' : 'Kaydet & Kontrol Et'}
                  </button>
                </div>
              </div>

              {updateInfo?.has_update && updateInfo.download_url && (
                <div className="space-y-2 rounded-xl border border-emerald-200 bg-emerald-50/70 p-3 text-xs dark:border-emerald-800 dark:bg-emerald-950/30">
                  {updateInfo.release_notes && (
                    <div className="whitespace-pre-wrap text-slate-700 dark:text-slate-300">
                      {updateInfo.release_notes}
                    </div>
                  )}
                  {dlState && dlState.status !== 'idle' && (
                    <div className="space-y-1">
                      <div className="h-2 w-full overflow-hidden rounded-full bg-emerald-200 dark:bg-emerald-900">
                        <div
                          className="h-full bg-emerald-600 transition-all"
                          style={{ width: `${dlState.percent}%` }}
                        />
                      </div>
                      <div className="font-medium text-emerald-800 dark:text-emerald-300">
                        {dlState.message}
                      </div>
                    </div>
                  )}
                  <button
                    type="button"
                    disabled={dlState?.status === 'downloading' || dlState?.status === 'installing'}
                    onClick={async () => {
                      const r = await fetch('/api/update/install', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ download_url: updateInfo.download_url }),
                      });
                      setDlState(await r.json());
                      const timer = window.setInterval(async () => {
                        try {
                          const sRes = await fetch('/api/update/download-status');
                          const s = await sRes.json();
                          setDlState(s);
                          if (s.status === 'failed' || s.status === 'installing') {
                            clearInterval(timer);
                          }
                        } catch {
                          clearInterval(timer);
                        }
                      }, 600);
                    }}
                    className="flex w-full items-center justify-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2.5 font-bold text-white hover:bg-emerald-500 disabled:opacity-50"
                  >
                    <Download size={14} /> İndir ve Otomatik Güncelle
                  </button>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
