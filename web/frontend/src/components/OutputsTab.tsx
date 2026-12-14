import React, { useState } from 'react';
import {
  Copy,
  Download,
  FolderOpen,
  Music,
  RefreshCw,
  Sparkles,
  Trash2,
} from 'lucide-react';
import { CaptionResult, MusicTrack, OutputVideo } from '../types';

interface Props {
  outputs: OutputVideo[];
  musicList: MusicTrack[];
  onRefresh: () => void;
}

export const OutputsTab: React.FC<Props> = ({ outputs, musicList, onRefresh }) => {
  const [selectedVideo, setSelectedVideo] = useState<string>('');
  const [swapTarget, setSwapTarget] = useState<string | null>(null);
  const [swapMusic, setSwapMusic] = useState<string>(musicList[0]?.dosya || '');
  const [swapStart, setSwapStart] = useState<string>('');
  const [swapping, setSwapping] = useState(false);

  const [captionFor, setCaptionFor] = useState<string | null>(null);
  const [captionTitle, setCaptionTitle] = useState('');
  const [captionSub, setCaptionSub] = useState('');
  const [captions, setCaptions] = useState<CaptionResult | null>(null);
  const [captionTone, setCaptionTone] = useState<'samimi' | 'kurumsal' | 'kisa'>('samimi');
  const [copied, setCopied] = useState(false);

  const activeUrl = selectedVideo
    ? `/api/outputs/file/${selectedVideo}`
    : outputs[0]?.url || '';

  const handleDelete = async (filename: string) => {
    if (!confirm(`"${filename}" kalıcı olarak silinsin mi?`)) return;
    await fetch(`/api/outputs/${encodeURIComponent(filename)}`, { method: 'DELETE' });
    if (selectedVideo === filename) setSelectedVideo('');
    onRefresh();
  };

  const handleSwap = async () => {
    if (!swapTarget || !swapMusic) return;
    setSwapping(true);
    try {
      const res = await fetch('/api/outputs/swap-music', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          video_filename: swapTarget,
          music_filename: swapMusic,
          music_start_sec: swapStart ? parseFloat(swapStart) : null,
        }),
      });
      const data = await res.json();
      if (data.filename) {
        setSelectedVideo(data.filename);
        setSwapTarget(null);
        onRefresh();
      }
    } finally {
      setSwapping(false);
    }
  };

  const handleGenerateCaption = async (filename: string) => {
    const cleanTitle = filename
      .replace(/\.mp4$/i, '')
      .replace(/^\d{8}_\d{4,6}_?/, '')
      .replace(/_/g, ' ');
    setCaptionFor(filename);
    setCaptionTitle(cleanTitle || 'Okul Etkinliği');
    const res = await fetch('/api/caption', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ baslik: cleanTitle || 'Okul Etkinliği', alt_baslik: captionSub }),
    });
    setCaptions(await res.json());
  };

  const handleCopy = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      {/* Left: Outputs List */}
      <div className="space-y-4 lg:col-span-7">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-slate-900 dark:text-slate-100">
            Üretilen Reels Videoları ({outputs.length})
          </h2>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => fetch('/api/outputs/open-folder', { method: 'POST' })}
              className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-xs transition hover:border-indigo-300 hover:bg-indigo-50/40 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            >
              <FolderOpen size={14} /> Klasörü Aç
            </button>
            <button
              type="button"
              onClick={onRefresh}
              className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 shadow-xs transition hover:border-indigo-300 hover:bg-indigo-50/40 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            >
              <RefreshCw size={14} /> Yenile
            </button>
          </div>
        </div>

        {outputs.length === 0 ? (
          <div className="rounded-2xl border-2 border-dashed border-slate-200 bg-white p-10 text-center text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900/50 dark:text-slate-400">
            Henüz `cikti/` klasöründe video yok. Stüdyo sekmesinden ilk videonuzu üretebilirsiniz.
          </div>
        ) : (
          <div className="space-y-3">
            {outputs.map((out) => {
              const isSelected = (selectedVideo || outputs[0]?.filename) === out.filename;
              return (
                <div
                  key={out.filename}
                  className={`rounded-2xl border p-4 transition ${
                    isSelected
                      ? 'border-indigo-500 bg-indigo-50/40 shadow-sm ring-2 ring-indigo-500/15 dark:bg-indigo-950/25'
                      : 'border-slate-200/90 bg-white shadow-[0_6px_24px_-12px_rgba(15,23,42,0.08)] hover:border-indigo-300 dark:border-slate-800 dark:bg-slate-900/60'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => setSelectedVideo(out.filename)}
                      className="text-left font-bold text-indigo-700 hover:underline dark:text-indigo-300"
                    >
                      {out.filename}
                    </button>
                    <div className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                      {out.resolution} • {out.duration} sn • {out.size_mb} MB
                    </div>
                  </div>

                  <div className="mt-3 flex flex-wrap gap-2">
                    <a
                      href={out.url}
                      download={out.filename}
                      className="flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white shadow-xs transition hover:bg-emerald-500"
                    >
                      <Download size={13} /> İndir
                    </a>
                    <button
                      type="button"
                      onClick={() => {
                        setSwapTarget(out.filename);
                        if (!swapMusic && musicList[0]) setSwapMusic(musicList[0].dosya);
                      }}
                      className="flex items-center gap-1.5 rounded-xl border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-800 transition hover:bg-amber-100 dark:border-amber-700/60 dark:bg-amber-600/20 dark:text-amber-200"
                    >
                      <Music size={13} /> ⚡ 3 sn&apos;de Müzik Değiştir
                    </button>
                    <button
                      type="button"
                      onClick={() => handleGenerateCaption(out.filename)}
                      className="flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white shadow-xs transition hover:bg-indigo-500"
                    >
                      <Sparkles size={13} /> Instagram Açıklaması
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(out.filename)}
                      className="ml-auto flex items-center gap-1 rounded-xl border border-rose-200 bg-rose-50 px-2.5 py-1.5 text-xs font-medium text-rose-600 transition hover:bg-rose-100 dark:border-rose-800/70 dark:bg-rose-950/40 dark:text-rose-400"
                    >
                      <Trash2 size={13} /> Sil
                    </button>
                  </div>

                  {/* Inline 3-Second Music Swap Drawer */}
                  {swapTarget === out.filename && (
                    <div className="mt-3 space-y-2.5 rounded-xl border border-amber-200 bg-amber-50/70 p-3.5 dark:border-amber-700/40 dark:bg-slate-950/80">
                      <div className="text-xs font-bold text-amber-800 dark:text-amber-300">
                        Video yeniden işlenmeden ses değiştirilecek:
                      </div>
                      <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                        <select
                          value={swapMusic}
                          onChange={(e) => setSwapMusic(e.target.value)}
                          className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-900 sm:col-span-2 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                        >
                          {musicList.map((m) => (
                            <option key={m.dosya} value={m.dosya}>
                              {m.dosya} ({m.bpm} BPM)
                            </option>
                          ))}
                        </select>
                        <input
                          type="number"
                          placeholder="Başlangıç sn (oto)"
                          value={swapStart}
                          onChange={(e) => setSwapStart(e.target.value)}
                          className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                        />
                      </div>
                      {swapMusic && (
                        <audio
                          controls
                          src={`/api/music/file/${swapMusic}`}
                          className="h-8 w-full"
                        />
                      )}
                      <div className="flex gap-2">
                        <button
                          type="button"
                          disabled={swapping}
                          onClick={handleSwap}
                          className="rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-500 disabled:opacity-50"
                        >
                          {swapping ? 'Değiştiriliyor...' : 'Müziği Uygula'}
                        </button>
                        <button
                          type="button"
                          onClick={() => setSwapTarget(null)}
                          className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
                        >
                          Kapat
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Inline Caption Generator */}
                  {captionFor === out.filename && captions && (
                    <div className="mt-3 space-y-2.5 rounded-xl border border-indigo-200 bg-indigo-50/50 p-3.5 dark:border-indigo-700/40 dark:bg-slate-950/80">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex gap-1 rounded-lg bg-white p-1 shadow-xs ring-1 ring-slate-200/80 dark:bg-slate-900 dark:ring-slate-800">
                          {(['samimi', 'kurumsal', 'kisa'] as const).map((tone) => (
                            <button
                              key={tone}
                              type="button"
                              onClick={() => setCaptionTone(tone)}
                              className={`rounded-md px-2.5 py-1 text-xs font-semibold ${
                                captionTone === tone
                                  ? 'bg-indigo-600 text-white'
                                  : 'text-slate-600 hover:text-slate-900 dark:text-slate-300'
                              }`}
                            >
                              {tone === 'kisa' ? 'Kısa' : tone === 'samimi' ? 'Samimi' : 'Kurumsal'}
                            </button>
                          ))}
                        </div>
                        <button
                          type="button"
                          onClick={() => handleCopy(captions[captionTone])}
                          className="flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500"
                        >
                          <Copy size={12} /> {copied ? 'Kopyalandı!' : 'Metni Kopyala'}
                        </button>
                      </div>
                      <div className="grid grid-cols-2 gap-2">
                        <input
                          value={captionTitle}
                          onChange={(e) => setCaptionTitle(e.target.value)}
                          placeholder="Konu başlığı"
                          className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                        />
                        <div className="flex gap-1">
                          <input
                            value={captionSub}
                            onChange={(e) => setCaptionSub(e.target.value)}
                            placeholder="Sınıf/Etkinlik"
                            className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
                          />
                          <button
                            type="button"
                            onClick={async () => {
                              const r = await fetch('/api/caption', {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ baslik: captionTitle, alt_baslik: captionSub }),
                              });
                              setCaptions(await r.json());
                            }}
                            className="rounded-lg border border-slate-200 bg-white px-2.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
                          >
                            Yenile
                          </button>
                        </div>
                      </div>
                      <textarea
                        readOnly
                        rows={6}
                        value={captions[captionTone]}
                        className="w-full rounded-xl border border-slate-200 bg-white p-2.5 text-xs leading-relaxed text-slate-800 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200"
                      />
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Right: Sticky Video Player */}
      <div className="lg:col-span-5">
        <div className="sticky top-20 flex flex-col items-center rounded-2xl border border-slate-200/90 bg-white p-5 shadow-[0_6px_28px_-10px_rgba(15,23,42,0.08)] dark:border-slate-800 dark:bg-slate-900/70">
          <div className="mb-3 text-sm font-bold text-slate-700 dark:text-slate-200">
            {selectedVideo || outputs[0]?.filename || 'Video Önizleme'}
          </div>
          {activeUrl ? (
            <video
              key={activeUrl}
              src={activeUrl}
              controls
              className="max-h-[540px] w-full max-w-[300px] rounded-2xl bg-black shadow-xl"
            />
          ) : (
            <div className="flex h-96 w-60 items-center justify-center rounded-2xl border-2 border-dashed border-slate-200 text-xs text-slate-400 dark:border-slate-700">
              Oynatılacak video seçin
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
