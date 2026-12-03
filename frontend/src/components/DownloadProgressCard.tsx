import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Clock,
  Download,
  FolderOpen,
  Gauge,
  HardDrive,
  ListMusic,
  Loader2,
  RotateCcw,
  XCircle,
} from 'lucide-react';
import type { DownloadProgressEvent, FormatMode } from '../types/media';
import { formatBytes, formatEta, formatSpeed } from '../utils/formatters';
import { getCompletedFileUrl } from '../services/api';

interface DownloadProgressCardProps {
  progress: DownloadProgressEvent;
  thumbnail: string | null;
  formatMode: FormatMode;
  selectedQuality: string;
  onCancel: () => void;
  isCancelling: boolean;
  onOpenFolder: () => void;
  onBackToSelection: () => void;
  onDownloadAnother: () => void;
}

export function DownloadProgressCard({
  progress,
  thumbnail,
  formatMode,
  selectedQuality,
  onCancel,
  isCancelling,
  onOpenFolder,
  onBackToSelection,
  onDownloadAnother,
}: DownloadProgressCardProps) {
  const isActive =
    progress.status === 'queued' ||
    progress.status === 'starting' ||
    progress.status === 'downloading' ||
    progress.status === 'processing';
  const isCompleted = progress.status === 'completed';
  const isCancelled = progress.status === 'cancelled';
  const isError = progress.status === 'error';

  const qualityLabel =
    formatMode === 'audio'
      ? `MP3 • ${selectedQuality.replace('kbps', ' kbps')}`
      : `MP4 • ${selectedQuality}`;

  const sizeDisplay = isCompleted
    ? formatBytes(progress.final_size_bytes ?? progress.downloaded_bytes)
    : progress.total_bytes
      ? `${formatBytes(progress.downloaded_bytes)} / ${formatBytes(progress.total_bytes)}`
      : progress.downloaded_bytes > 0
        ? formatBytes(progress.downloaded_bytes)
        : 'Calculating...';

  const etaDisplay = isCompleted
    ? 'Completed'
    : progress.status === 'processing'
      ? 'Almost done'
      : isActive
        ? formatEta(progress.eta_seconds)
        : '—';

  const speedDisplay =
    progress.status === 'downloading' && progress.speed_bytes_per_sec
      ? formatSpeed(progress.speed_bytes_per_sec)
      : qualityLabel;

  const isMusicPlaylist = progress.media_kind === 'music_playlist';
  const playlistUnit = isMusicPlaylist ? 'song' : 'video';

  const clampedItemPct = Math.min(100, Math.max(0, progress.percent));
  const clampedOverallPct = Math.min(100, Math.max(0, progress.overall_percent));

  return (
    <section className="glass-panel animate-glass-reveal mx-auto w-full max-w-2xl rounded-3xl p-5 sm:p-7">
      {/* Status & Playlist Header */}
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="flex min-w-0 flex-1 items-center gap-3.5">
          {thumbnail && (
            <img
              src={thumbnail}
              alt=""
              className="hidden h-14 w-20 shrink-0 rounded-xl object-cover ring-1 ring-white/15 sm:block"
            />
          )}
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              {isCompleted ? (
                <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-400/30 bg-emerald-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-200">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  <span>Completed</span>
                </span>
              ) : isError ? (
                <span className="inline-flex items-center gap-1.5 rounded-full border border-rose-400/35 bg-rose-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-rose-200">
                  <XCircle className="h-3.5 w-3.5" />
                  <span>Failed</span>
                </span>
              ) : isCancelled ? (
                <span className="inline-flex items-center gap-1.5 rounded-full border border-amber-400/30 bg-amber-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-amber-200">
                  <XCircle className="h-3.5 w-3.5" />
                  <span>Cancelled</span>
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 rounded-full border border-rose-400/30 bg-rose-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-rose-200">
                  <Loader2 className="h-3 w-3 animate-spin" />
                  <span>{progress.status === 'processing' ? 'Processing' : 'Downloading'}</span>
                </span>
              )}

              {progress.is_playlist && (
                <span className="font-mono-num inline-flex items-center gap-1.5 rounded-full border border-violet-400/30 bg-violet-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-violet-200">
                  <ListMusic className="h-3 w-3" />
                  {isCompleted ? (
                    <span>
                      {progress.completed_count} of {progress.playlist_total} {playlistUnit}s
                    </span>
                  ) : (
                    <span>
                      Downloading {progress.playlist_index} of {progress.playlist_total}
                    </span>
                  )}
                </span>
              )}

              <span className="font-mono-num rounded-full border border-white/10 bg-white/6 px-2.5 py-0.5 text-[11px] text-slate-300">
                {qualityLabel}
              </span>
            </div>

            <h2 className="font-display mt-2 truncate text-base font-semibold text-white sm:text-lg">
              {progress.is_playlist && progress.playlist_title
                ? progress.playlist_title
                : progress.current_title}
            </h2>

            {progress.is_playlist && !isCompleted && (
              <p className="mt-0.5 truncate text-xs text-slate-400">
                Now downloading:{' '}
                <span className="text-slate-200">{progress.current_title}</span>
              </p>
            )}
          </div>
        </div>

        <div className="font-mono-num text-right">
          <div className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
            {Math.round(progress.is_playlist ? clampedOverallPct : clampedItemPct)}%
          </div>
          {progress.is_playlist && !isCompleted && (
            <div className="text-[11px] text-slate-400">overall</div>
          )}
        </div>
      </div>

      {/* Progress Bars */}
      <div className="mt-5 space-y-3.5">
        {/* Primary bar (single item or overall playlist) */}
        <div>
          <div className="mb-1.5 flex items-center justify-between text-xs">
            <span className="text-slate-300">{progress.phase || 'Working...'}</span>
            {progress.is_playlist && !isCompleted && (
              <span className="font-mono-num text-slate-400">
                Item {progress.playlist_index}/{progress.playlist_total} • {Math.round(clampedItemPct)}%
              </span>
            )}
          </div>

          <div className="relative h-3 w-full overflow-hidden rounded-full bg-white/[0.07] ring-1 ring-inset ring-white/10">
            <div
              className={`relative h-full rounded-full transition-all duration-300 ease-out ${
                isCompleted
                  ? 'bg-gradient-to-r from-emerald-400 via-teal-400 to-cyan-400'
                  : isError
                    ? 'bg-gradient-to-r from-rose-600 to-red-500'
                    : isCancelled
                      ? 'bg-gradient-to-r from-amber-500 to-orange-400'
                      : 'progress-shimmer bg-gradient-to-r from-rose-500 via-pink-500 to-violet-500'
              }`}
              style={{ width: `${progress.is_playlist ? clampedItemPct : clampedItemPct}%` }}
            />
          </div>
        </div>

        {/* Secondary overall playlist progress bar */}
        {progress.is_playlist && (
          <div>
            <div className="mb-1 flex items-center justify-between text-[11px] text-slate-400">
              <span>Overall playlist progress</span>
              <span className="font-mono-num">
                {progress.completed_count} finished of {progress.playlist_total}
              </span>
            </div>
            <div className="h-1.5 w-full overflow-hidden rounded-full bg-white/[0.06]">
              <div
                className={`h-full rounded-full transition-all duration-300 ease-out ${
                  isCompleted
                    ? 'bg-emerald-400'
                    : 'bg-gradient-to-r from-violet-400 to-sky-400'
                }`}
                style={{ width: `${clampedOverallPct}%` }}
              />
            </div>
          </div>
        )}
      </div>

      {/* Live Telemetry Stat Cards (File Size, Time Left, Speed/Quality) */}
      <div className="mt-5 grid grid-cols-1 gap-2.5 sm:grid-cols-3">
        <div className="glass-subtle rounded-2xl px-3.5 py-3">
          <div className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wider text-slate-400">
            <HardDrive className="h-3.5 w-3.5 text-rose-300" />
            <span>{isCompleted ? 'Total Size' : 'File Size'}</span>
          </div>
          <div className="font-mono-num mt-1 truncate text-sm font-semibold text-white">
            {sizeDisplay}
          </div>
        </div>

        <div className="glass-subtle rounded-2xl px-3.5 py-3">
          <div className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wider text-slate-400">
            <Clock className="h-3.5 w-3.5 text-violet-300" />
            <span>Time Left</span>
          </div>
          <div className="font-mono-num mt-1 truncate text-sm font-semibold text-white">
            {etaDisplay}
          </div>
        </div>

        <div className="glass-subtle rounded-2xl px-3.5 py-3">
          <div className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wider text-slate-400">
            <Gauge className="h-3.5 w-3.5 text-sky-300" />
            <span>{progress.status === 'downloading' ? 'Speed' : 'Format'}</span>
          </div>
          <div className="font-mono-num mt-1 truncate text-sm font-semibold text-white">
            {speedDisplay}
          </div>
        </div>
      </div>

      {/* Error Message */}
      {isError && progress.error_message && (
        <div className="mt-4 flex items-start gap-2.5 rounded-2xl border border-rose-400/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-200 sm:text-sm">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
          <span>{progress.error_message}</span>
        </div>
      )}

      {/* Skipped Playlist Items Summary */}
      {progress.skipped_items.length > 0 && (
        <div className="mt-4 rounded-2xl border border-amber-400/25 bg-amber-500/10 px-4 py-3 text-xs text-amber-100">
          <p className="font-semibold text-amber-200">
            Skipped {progress.skipped_items.length} unavailable{' '}
            {progress.skipped_items.length === 1 ? 'item' : 'items'}:
          </p>
          <ul className="mt-1.5 space-y-1 text-amber-100/80">
            {progress.skipped_items.slice(0, 4).map((item) => (
              <li key={item.index} className="truncate">
                #{item.index} {item.title}
                {item.reason ? ` — ${item.reason}` : ''}
              </li>
            ))}
            {progress.skipped_items.length > 4 && (
              <li>+ {progress.skipped_items.length - 4} more</li>
            )}
          </ul>
        </div>
      )}

      {/* Saved Destination Path */}
      {isCompleted && progress.output_dir && (
        <div className="glass-subtle mt-4 flex items-center justify-between gap-3 rounded-2xl px-4 py-2.5 text-xs">
          <span className="truncate text-slate-400">
            Saved to:{' '}
            <span className="font-mono-num text-slate-200">
              {progress.is_playlist
                ? progress.output_dir
                : progress.output_path || progress.output_dir}
            </span>
          </span>
        </div>
      )}

      {/* Controls */}
      <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
        {isActive ? (
          <>
            <span className="text-xs text-slate-400">
              Saving automatically to your YTDown folder
            </span>
            <button
              type="button"
              onClick={onCancel}
              disabled={isCancelling}
              className="glass-btn-secondary inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium text-rose-200 hover:border-rose-400/40 hover:bg-rose-500/15 disabled:opacity-50"
            >
              <XCircle className="h-4 w-4" />
              <span>{isCancelling ? 'Cancelling...' : 'Cancel Download'}</span>
            </button>
          </>
        ) : isCompleted ? (
          <>
            <button
              type="button"
              onClick={onDownloadAnother}
              className="glass-btn-secondary inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium text-slate-200"
            >
              <RotateCcw className="h-4 w-4" />
              <span>Download Another</span>
            </button>

            <div className="flex flex-wrap items-center gap-2.5">
              {!progress.is_playlist && progress.output_path && (
                <a
                  href={getCompletedFileUrl(progress.job_id)}
                  download={progress.output_filename || undefined}
                  className="glass-btn-secondary inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium text-slate-100"
                >
                  <Download className="h-4 w-4" />
                  <span>Save Copy</span>
                </a>
              )}

              <button
                type="button"
                onClick={onOpenFolder}
                className="glass-btn-primary inline-flex items-center gap-2 rounded-xl px-5 py-2.5 text-sm font-semibold text-white"
              >
                <FolderOpen className="h-4 w-4" />
                <span>Open Folder</span>
              </button>
            </div>
          </>
        ) : (
          <>
            <button
              type="button"
              onClick={onDownloadAnother}
              className="glass-btn-secondary inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-medium text-slate-300"
            >
              <RotateCcw className="h-4 w-4" />
              <span>New Link</span>
            </button>

            <button
              type="button"
              onClick={onBackToSelection}
              className="glass-btn-primary inline-flex items-center gap-2 rounded-xl px-5 py-2.5 text-sm font-semibold text-white"
            >
              <ArrowLeft className="h-4 w-4" />
              <span>Back to Formats</span>
            </button>
          </>
        )}
      </div>
    </section>
  );
}

