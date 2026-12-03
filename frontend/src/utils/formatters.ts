import type { MediaKind } from '../types/media';

export function formatBytes(bytes: number | null | undefined): string {
  if (bytes === null || bytes === undefined || !Number.isFinite(bytes) || bytes <= 0) {
    return '—';
  }
  const units = ['B', 'KB', 'MB', 'GB', 'TB'];
  let value = bytes;
  let unitIndex = 0;
  while (value >= 1024 && unitIndex < units.length - 1) {
    value /= 1024;
    unitIndex += 1;
  }
  const precision = unitIndex >= 2 ? (value >= 100 ? 1 : 2) : 0;
  return `${value.toFixed(precision)} ${units[unitIndex]}`;
}

export function formatSpeed(bytesPerSec: number | null | undefined): string {
  if (!bytesPerSec || !Number.isFinite(bytesPerSec) || bytesPerSec <= 0) {
    return '—';
  }
  return `${formatBytes(bytesPerSec)}/s`;
}

export function formatEta(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined || !Number.isFinite(seconds) || seconds < 0) {
    return 'Estimating...';
  }
  if (seconds === 0) {
    return 'Done';
  }
  const hrs = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);

  if (hrs > 0) {
    return `${hrs}h ${mins}m left`;
  }
  if (mins > 0) {
    return `${mins}m ${secs.toString().padStart(2, '0')}s left`;
  }
  return `${secs}s left`;
}

export function formatDuration(seconds: number | null | undefined): string {
  if (!seconds || !Number.isFinite(seconds) || seconds <= 0) {
    return '';
  }
  const hrs = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  const secs = Math.floor(seconds % 60);

  if (hrs > 0) {
    return `${hrs}:${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  }
  return `${mins}:${secs.toString().padStart(2, '0')}`;
}

export function getMediaKindMeta(kind: MediaKind): {
  label: string;
  accentClass: string;
} {
  switch (kind) {
    case 'music':
      return {
        label: 'YouTube Music',
        accentClass: 'bg-fuchsia-500/15 text-fuchsia-200 border-fuchsia-400/30',
      };
    case 'music_playlist':
      return {
        label: 'YT Music Playlist',
        accentClass: 'bg-violet-500/15 text-violet-200 border-violet-400/30',
      };
    case 'video_playlist':
      return {
        label: 'YouTube Playlist',
        accentClass: 'bg-sky-500/15 text-sky-200 border-sky-400/30',
      };
    default:
      return {
        label: 'YouTube Video',
        accentClass: 'bg-rose-500/15 text-rose-200 border-rose-400/30',
      };
  }
}

