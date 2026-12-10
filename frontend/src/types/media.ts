export type MediaKind = 'video' | 'video_playlist' | 'music' | 'music_playlist';
export type SourcePlatform = 'youtube' | 'youtube_music';
export type FormatMode = 'video' | 'audio';
export type AnalyzeScope = 'auto' | 'single' | 'playlist';

export type DownloadStatus =
  | 'queued'
  | 'starting'
  | 'downloading'
  | 'processing'
  | 'completed'
  | 'cancelled'
  | 'error';

export interface DeveloperInfo {
  name: string;
  github: string;
  linkedin: string;
  email: string;
  repository: string;
}

export interface SystemInfo {
  app_name: string;
  version: string;
  description: string;
  license: string;
  developer: DeveloperInfo;
  yt_dlp_version: string;
  ffmpeg_available: boolean;
  ffmpeg_dir: string | null;
  download_dir: string;
  config_path: string;
  cookies_configured: boolean;
  is_desktop: boolean;
}

export interface AppSettings {
  download_dir: string;
  default_download_dir: string;
  cookies_file: string | null;
  cookies_file_exists: boolean;
  config_path: string;
  is_desktop: boolean;
}

export interface SettingsUpdatePayload {
  download_dir?: string;
  cookies_file?: string | null;
  clear_cookies?: boolean;
}

export interface VideoQualityOption {
  id: string;
  label: string;
  height: number;
  fps: number | null;
  ext: string;
  estimated_size_bytes: number | null;
  badge: string | null;
}

export interface AudioQualityOption {
  id: string;
  label: string;
  bitrate_kbps: number;
  ext: string;
  estimated_size_bytes: number | null;
  badge: string | null;
}

export interface PlaylistEntry {
  index: number;
  id: string;
  title: string;
  artist: string | null;
  duration: number | null;
  thumbnail: string | null;
  url: string;
}

export interface AnalyzeResponse {
  url: string;
  normalized_url: string;
  media_kind: MediaKind;
  source_platform: SourcePlatform;
  is_playlist: boolean;
  has_playlist_context: boolean;
  playlist_url: string | null;
  single_url: string | null;
  default_mode: FormatMode;
  title: string;
  uploader: string | null;
  thumbnail: string | null;
  duration: number | null;
  item_count: number;
  video_qualities: VideoQualityOption[];
  audio_qualities: AudioQualityOption[];
  entries: PlaylistEntry[];
}

export interface DownloadRequestPayload {
  url: string;
  format_type: FormatMode;
  quality: string;
  is_playlist: boolean;
  media_kind: MediaKind;
  title?: string;
  selected_indices?: number[];
}

export interface SkippedItem {
  index: number;
  title: string;
  reason: string;
}

export interface DownloadProgressEvent {
  job_id: string;
  status: DownloadStatus;
  phase: string;
  is_playlist: boolean;
  media_kind: MediaKind;
  playlist_title: string | null;
  playlist_total: number;
  playlist_index: number;
  current_title: string;
  percent: number;
  overall_percent: number;
  downloaded_bytes: number;
  total_bytes: number | null;
  speed_bytes_per_sec: number | null;
  eta_seconds: number | null;
  output_dir: string | null;
  output_path: string | null;
  output_filename: string | null;
  final_size_bytes: number | null;
  completed_count: number;
  failed_count: number;
  skipped_items: SkippedItem[];
  error_message: string | null;
}

