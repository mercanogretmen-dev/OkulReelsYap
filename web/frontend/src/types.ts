export interface BrandConfig {
  okul_adi: string;
  instagram: string;
  slogan: string;
  ana_renk: string;
  ikincil_renk: string;
  arka_plan_renk: string;
  yazi_rengi: string;
  logo_yolu: string;
  logo_boyutu: number;
  logo_konumu: 'sol_ust' | 'sag_ust' | 'sol_alt' | 'sag_alt';
  logo_opaklik: number;
  logo_goster: boolean;
  lut_yolu: string;
  renk_iyilestirme: boolean;
  varsayilan_sure: number;
  fps: number;
  genislik: number;
  yukseklik: number;
  stabilizasyon: boolean;
  varsayilan_gecis: string;
  gecis_suresi: number;
  ilerleme_cubugu: boolean;
  ortam_sesi_seviyesi: number;
  has_logo?: boolean;
  has_lut?: boolean;
  all_xfade_effects?: string[];
}

export interface MediaItem {
  filename: string;
  type: 'video' | 'photo';
  size_mb: number;
  width: number;
  height: number;
  duration: number;
  thumb_url: string;
  file_url: string;
}

export interface StudioMediaSelection {
  filename: string;
  included: boolean;
  start_sec?: string;
  duration?: string;
}

export interface MusicTrack {
  dosya: string;
  tema: string;
  bpm: number;
  sure: number;
  aciklama: string;
  anahtar_kelimeler: string[];
  file_url: string;
}

export interface PlanTimelineItem {
  filename: string;
  type: 'video' | 'photo';
  start_at: number;
  duration: number;
  transition: string;
  thumb_url: string;
  file_url: string;
}

export interface PlanPreview {
  auto_duration: number;
  target_duration: number;
  outro_duration: number;
  total_with_outro: number;
  preset_name: string;
  transition_list: string[];
  transition_dur: number;
  music_file: string | null;
  music_reason: string;
  music_desc: string;
  music_bpm: number;
  music_duration: number;
  music_start_sec: number;
  music_url: string | null;
  timeline: PlanTimelineItem[];
}

export interface JobStatus {
  job_id: string;
  status: 'running' | 'completed' | 'failed' | 'cancelled';
  percent: number;
  step: number;
  total_steps: number;
  message: string;
  logs: string[];
  elapsed_sec: number;
  output_file: string | null;
  is_draft: boolean;
  baslik: string;
  alt_baslik: string;
  konu: string;
  error: string | null;
}

export interface OutputVideo {
  filename: string;
  size_mb: number;
  duration: number;
  resolution: string;
  modified_ts: number;
  url: string;
}

export interface StudioPreset {
  id: string;
  name: string;
  settings: Record<string, unknown>;
}

export interface CaptionResult {
  samimi: string;
  kurumsal: string;
  kisa: string;
  hashtags: string;
}
