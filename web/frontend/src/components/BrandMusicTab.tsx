import React, { useState } from 'react';
import { Palette, Save, Trash2, Upload } from 'lucide-react';
import { BrandConfig, MusicTrack } from '../types';

interface Props {
  config: BrandConfig;
  musicList: MusicTrack[];
  logoVersion: number;
  onConfigSaved: (cfg: BrandConfig) => void;
  onLogoUploaded: () => void;
  onMusicRefresh: () => void;
}

export const BrandMusicTab: React.FC<Props> = ({
  config,
  musicList,
  logoVersion,
  onConfigSaved,
  onLogoUploaded,
  onMusicRefresh,
}) => {
  const [draft, setDraft] = useState<BrandConfig>(config);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');
  const [themeFilter, setThemeFilter] = useState('tumu');
  const [uploadingMusic, setUploadingMusic] = useState(false);
  const [newTema, setNewTema] = useState('genel');
  const [newKeywords, setNewKeywords] = useState('');

  const handleSave = async () => {
    setSaving(true);
    try {
      const res = await fetch('/api/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(draft),
      });
      const updated = await res.json();
      onConfigSaved(updated);
      setSavedMsg('Ayarlar kaydedildi.');
      setTimeout(() => setSavedMsg(''), 2500);
    } finally {
      setSaving(false);
    }
  };

  const handleExtractColors = async () => {
    const res = await fetch('/api/brand/extract-colors', { method: 'POST' });
    if (res.ok) {
      const cols = await res.json();
      setDraft((d) => ({ ...d, ...cols }));
    }
  };

  const handleLogoUpload = async (file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    await fetch('/api/brand/logo', { method: 'POST', body: fd });
    onLogoUploaded();
  };

  const handleLutUpload = async (file: File) => {
    const fd = new FormData();
    fd.append('file', file);
    const res = await fetch('/api/brand/lut', { method: 'POST', body: fd });
    if (res.ok) {
      setDraft((d) => ({ ...d, has_lut: true }));
    }
  };

  const handleMusicUpload = async (file: File) => {
    setUploadingMusic(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      fd.append('tema', newTema);
      fd.append('anahtar_kelimeler', newKeywords);
      await fetch('/api/music/upload', { method: 'POST', body: fd });
      setNewKeywords('');
      onMusicRefresh();
    } finally {
      setUploadingMusic(false);
    }
  };

  const themes = ['tumu', ...Array.from(new Set(musicList.map((m) => m.tema)))];
  const filteredMusic =
    themeFilter === 'tumu'
      ? musicList
      : musicList.filter((m) => m.tema === themeFilter);

  const inputCls =
    'w-full rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 outline-none transition focus:border-indigo-500 focus:ring-4 focus:ring-indigo-500/10 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100';

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      {/* Brand Identity Section */}
      <div className="space-y-4 rounded-2xl border border-slate-200/90 bg-white p-5 shadow-[0_6px_28px_-10px_rgba(15,23,42,0.08)] lg:col-span-5 dark:border-slate-800 dark:bg-slate-900/60">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-slate-900 dark:text-slate-100">
            🏫 Okul Marka & Logo Ayarları
          </h2>
          <button
            type="button"
            onClick={handleSave}
            disabled={saving}
            className="flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm shadow-indigo-600/20 hover:bg-indigo-500"
          >
            <Save size={14} /> {saving ? 'Kaydediliyor...' : 'Kaydet'}
          </button>
        </div>
        {savedMsg && (
          <div className="rounded-lg bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-700 dark:bg-emerald-950/50 dark:text-emerald-300">
            {savedMsg}
          </div>
        )}

        <div className="space-y-3 text-sm">
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-400">
              Okul Adı
            </label>
            <input
              value={draft.okul_adi}
              onChange={(e) => setDraft({ ...draft, okul_adi: e.target.value })}
              className={inputCls}
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-400">
                Instagram
              </label>
              <input
                value={draft.instagram}
                onChange={(e) => setDraft({ ...draft, instagram: e.target.value })}
                className={inputCls}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-600 dark:text-slate-400">
                Slogan
              </label>
              <input
                value={draft.slogan}
                onChange={(e) => setDraft({ ...draft, slogan: e.target.value })}
                className={inputCls}
              />
            </div>
          </div>

          {/* Colors */}
          <div className="pt-1">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-bold text-slate-700 dark:text-slate-300">
                Kurumsal Renkler
              </span>
              <button
                type="button"
                onClick={handleExtractColors}
                className="flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs font-semibold text-slate-700 shadow-xs hover:border-indigo-300 hover:bg-indigo-50/50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
              >
                <Palette size={12} /> Logodan Renkleri Çek
              </button>
            </div>
            <div className="grid grid-cols-4 gap-2">
              {[
                { key: 'ana_renk', label: 'Ana' },
                { key: 'ikincil_renk', label: 'İkincil' },
                { key: 'arka_plan_renk', label: 'Zemin' },
                { key: 'yazi_rengi', label: 'Yazı' },
              ].map((c) => (
                <label
                  key={c.key}
                  className="flex cursor-pointer flex-col items-center gap-1 rounded-xl border border-slate-200 bg-slate-50/70 p-2 text-[11px] font-semibold text-slate-700 hover:border-indigo-300 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300"
                >
                  <input
                    type="color"
                    value={String(draft[c.key as keyof BrandConfig] || '#ffffff')}
                    onChange={(e) => setDraft({ ...draft, [c.key]: e.target.value })}
                    className="h-7 w-full cursor-pointer rounded bg-transparent"
                  />
                  <span>{c.label}</span>
                </label>
              ))}
            </div>
          </div>

          {/* Logo Settings */}
          <div className="space-y-3 rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 dark:border-slate-800 dark:bg-slate-950/70">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                {config.has_logo && (
                  <img
                    src={`/api/brand/logo-file?v=${logoVersion}`}
                    alt="Logo"
                    className="h-11 w-11 rounded-lg bg-white object-contain p-0.5 shadow-xs dark:bg-slate-900"
                  />
                )}
                <div>
                  <div className="text-xs font-bold text-slate-800 dark:text-slate-200">
                    Köşe Okul Logosu
                  </div>
                  <label className="mt-1 inline-flex cursor-pointer items-center gap-1 text-[11px] font-semibold text-indigo-600 hover:underline dark:text-indigo-400">
                    <Upload size={11} /> Yeni Logo Yükle (PNG)
                    <input
                      type="file"
                      accept="image/png,image/*"
                      className="hidden"
                      onChange={(e) => e.target.files?.[0] && handleLogoUpload(e.target.files[0])}
                    />
                  </label>
                </div>
              </div>
              <label className="flex items-center gap-1.5 text-xs font-medium text-slate-700 dark:text-slate-300">
                <input
                  type="checkbox"
                  className="accent-indigo-600"
                  checked={draft.logo_goster}
                  onChange={(e) => setDraft({ ...draft, logo_goster: e.target.checked })}
                />
                Videoda Göster
              </label>
            </div>

            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <label className="mb-1 block font-medium text-slate-600 dark:text-slate-400">
                  Boyut: {draft.logo_boyutu} px
                </label>
                <input
                  type="range"
                  min={60}
                  max={240}
                  value={draft.logo_boyutu}
                  onChange={(e) => setDraft({ ...draft, logo_boyutu: Number(e.target.value) })}
                  className="w-full accent-indigo-600"
                />
              </div>
              <div>
                <label className="mb-1 block font-medium text-slate-600 dark:text-slate-400">
                  Opaklık: %{Math.round((draft.logo_opaklik ?? 0.94) * 100)}
                </label>
                <input
                  type="range"
                  min={20}
                  max={100}
                  value={Math.round((draft.logo_opaklik ?? 0.94) * 100)}
                  onChange={(e) =>
                    setDraft({ ...draft, logo_opaklik: Number(e.target.value) / 100 })
                  }
                  className="w-full accent-indigo-600"
                />
              </div>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600 dark:text-slate-400">
                Köşe Konumu
              </label>
              <div className="grid grid-cols-4 gap-1.5 text-xs">
                {[
                  { id: 'sol_ust', label: 'Sol Üst' },
                  { id: 'sag_ust', label: 'Sağ Üst' },
                  { id: 'sol_alt', label: 'Sol Alt' },
                  { id: 'sag_alt', label: 'Sağ Alt' },
                ].map((pos) => (
                  <button
                    key={pos.id}
                    type="button"
                    onClick={() =>
                      setDraft({ ...draft, logo_konumu: pos.id as BrandConfig['logo_konumu'] })
                    }
                    className={`rounded-lg py-1.5 font-semibold transition ${
                      draft.logo_konumu === pos.id
                        ? 'bg-indigo-600 text-white shadow-xs'
                        : 'border border-slate-200 bg-white text-slate-700 hover:border-indigo-300 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300'
                    }`}
                  >
                    {pos.label}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* LUT (.cube) */}
          <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50/70 p-3 text-xs dark:border-slate-800 dark:bg-slate-950/70">
            <div>
              <div className="font-bold text-slate-800 dark:text-slate-200">
                Sinematik Renk Profili (.cube LUT)
              </div>
              <div className="text-slate-500 dark:text-slate-400">
                {draft.has_lut ? 'Özel renk.cube aktif' : 'Varsayılan canlı renk dengelemesi'}
              </div>
            </div>
            <div className="flex gap-2">
              <label className="cursor-pointer rounded-lg border border-slate-200 bg-white px-2.5 py-1 font-semibold text-slate-700 hover:border-indigo-300 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200">
                Yükle (.cube)
                <input
                  type="file"
                  accept=".cube"
                  className="hidden"
                  onChange={(e) => e.target.files?.[0] && handleLutUpload(e.target.files[0])}
                />
              </label>
              {draft.has_lut && (
                <button
                  type="button"
                  onClick={async () => {
                    await fetch('/api/brand/lut', { method: 'DELETE' });
                    setDraft({ ...draft, has_lut: false });
                  }}
                  className="rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1 font-semibold text-rose-600 dark:border-rose-800 dark:bg-rose-950/40 dark:text-rose-400"
                >
                  Kaldır
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Music Library Section */}
      <div className="space-y-4 rounded-2xl border border-slate-200/90 bg-white p-5 shadow-[0_6px_28px_-10px_rgba(15,23,42,0.08)] lg:col-span-7 dark:border-slate-800 dark:bg-slate-900/60">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-bold text-slate-900 dark:text-slate-100">
            🎵 Okul Müzik Kütüphanesi ({musicList.length})
          </h2>
          <div className="flex flex-wrap gap-1.5">
            {themes.map((t) => (
              <button
                key={t}
                type="button"
                onClick={() => setThemeFilter(t)}
                className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                  themeFilter === t
                    ? 'bg-indigo-600 text-white shadow-xs'
                    : 'border border-slate-200 bg-white text-slate-600 hover:border-indigo-300 hover:text-indigo-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300'
                }`}
              >
                {t === 'tumu' ? 'Tümü' : t}
              </button>
            ))}
          </div>
        </div>

        {/* Upload New Music */}
        <div className="grid grid-cols-1 gap-2 rounded-xl border border-slate-200 bg-slate-50/80 p-3 sm:grid-cols-4 dark:border-slate-800 dark:bg-slate-950/70">
          <input
            value={newTema}
            onChange={(e) => setNewTema(e.target.value)}
            placeholder="Tema (ör. teknoloji)"
            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
          />
          <input
            value={newKeywords}
            onChange={(e) => setNewKeywords(e.target.value)}
            placeholder="Anahtar kelimeler (virgüllü)"
            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-900 sm:col-span-2 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-100"
          />
          <label className="flex cursor-pointer items-center justify-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white shadow-xs hover:bg-emerald-500">
            <Upload size={13} /> {uploadingMusic ? 'Analiz...' : 'MP3 / WAV Ekle'}
            <input
              type="file"
              accept=".mp3,.wav,.m4a,.aac,.ogg"
              className="hidden"
              onChange={(e) => e.target.files?.[0] && handleMusicUpload(e.target.files[0])}
            />
          </label>
        </div>

        {/* Track List */}
        <div className="max-h-[540px] space-y-2.5 overflow-y-auto pr-1">
          {filteredMusic.map((m) => (
            <div
              key={m.dosya}
              className="flex flex-col gap-2 rounded-xl border border-slate-200 bg-slate-50/60 p-3 transition hover:border-indigo-200 dark:border-slate-800 dark:bg-slate-950/60"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="text-sm font-bold text-slate-900 dark:text-slate-100">
                    {m.dosya}
                  </div>
                  <div className="text-xs text-slate-500 dark:text-slate-400">
                    Tema:{' '}
                    <span className="font-semibold text-indigo-600 dark:text-indigo-300">
                      {m.tema}
                    </span>{' '}
                    • {m.bpm} BPM • {m.sure} sn — {m.aciklama}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={async () => {
                    if (!confirm(`"${m.dosya}" silinsin mi?`)) return;
                    await fetch(`/api/music/${encodeURIComponent(m.dosya)}`, { method: 'DELETE' });
                    onMusicRefresh();
                  }}
                  className="rounded-lg p-1.5 text-rose-500 hover:bg-rose-50 dark:text-rose-400 dark:hover:bg-rose-950/60"
                  title="Sil"
                >
                  <Trash2 size={14} />
                </button>
              </div>
              <audio controls src={m.file_url} className="h-8 w-full" preload="none" />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
