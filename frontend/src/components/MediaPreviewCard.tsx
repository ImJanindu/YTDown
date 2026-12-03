import {
  Clock,
  Download,
  Film,
  ListMusic,
  ListVideo,
  Loader2,
  Music2,
  RotateCcw,
  User,
} from 'lucide-react';
import type { AnalyzeResponse, AnalyzeScope, FormatMode } from '../types/media';
import { formatDuration, getMediaKindMeta } from '../utils/formatters';
import { PlaylistItemsDrawer } from './PlaylistItemsDrawer';
import { QualitySelector } from './QualitySelector';

interface MediaPreviewCardProps {
  analysis: AnalyzeResponse;
  formatMode: FormatMode;
  onFormatModeChange: (mode: FormatMode) => void;
  selectedQuality: string;
  onSelectQuality: (qualityId: string) => void;
  selectedIndices: number[];
  onToggleIndex: (index: number) => void;
  onSelectAll: () => void;
  onClearAll: () => void;
  onSwitchScope: (scope: AnalyzeScope) => void;
  isSwitchingScope: boolean;
  onStartDownload: () => void;
  isStartingDownload: boolean;
  onReset: () => void;
}

export function MediaPreviewCard({
  analysis,
  formatMode,
  onFormatModeChange,
  selectedQuality,
  onSelectQuality,
  selectedIndices,
  onToggleIndex,
  onSelectAll,
  onClearAll,
  onSwitchScope,
  isSwitchingScope,
  onStartDownload,
  isStartingDownload,
  onReset,
}: MediaPreviewCardProps) {
  const kindMeta = getMediaKindMeta(analysis.media_kind);
  const isMusic = analysis.source_platform === 'youtube_music';
  const durationText = formatDuration(analysis.duration);

  const KindIcon =
    analysis.media_kind === 'music'
      ? Music2
      : analysis.media_kind === 'music_playlist'
        ? ListMusic
        : analysis.media_kind === 'video_playlist'
          ? ListVideo
          : Film;

  const canStart =
    Boolean(selectedQuality) &&
    !isStartingDownload &&
    !isSwitchingScope &&
    (!analysis.is_playlist || selectedIndices.length > 0);

  const selectedLabel =
    formatMode === 'audio'
      ? `${selectedQuality.replace('kbps', ' kbps')} MP3`
      : `${selectedQuality} MP4`;

  return (
    <section className="glass-panel animate-glass-reveal mx-auto mt-6 w-full max-w-2xl rounded-3xl p-5 sm:p-7">
      {/* Media Metadata Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
        <div
          className={`relative shrink-0 overflow-hidden rounded-2xl bg-slate-900/80 ring-1 ring-white/15 ${
            isMusic && !analysis.is_playlist
              ? 'h-28 w-28 self-center sm:h-28 sm:w-28'
              : 'aspect-video w-full sm:w-48'
          }`}
        >
          {analysis.thumbnail ? (
            <img
              src={analysis.thumbnail}
              alt={analysis.title}
              className="h-full w-full object-cover"
            />
          ) : (
            <div className="flex h-full w-full items-center justify-center text-slate-500">
              <KindIcon className="h-8 w-8" />
            </div>
          )}

          {analysis.is_playlist ? (
            <span className="font-mono-num absolute bottom-2 right-2 rounded-lg bg-black/75 px-2 py-0.5 text-[11px] font-medium text-white backdrop-blur-md">
              {analysis.item_count} {isMusic ? 'songs' : 'videos'}
            </span>
          ) : (
            durationText && (
              <span className="font-mono-num absolute bottom-2 right-2 rounded-lg bg-black/75 px-2 py-0.5 text-[11px] font-medium text-white backdrop-blur-md">
                {durationText}
              </span>
            )
          )}
        </div>

        <div className="min-w-0 flex-1 space-y-2">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide ${kindMeta.accentClass}`}
            >
              <KindIcon className="h-3 w-3" />
              <span>{kindMeta.label}</span>
            </span>

            {analysis.has_playlist_context && (
              <div className="glass-subtle inline-flex items-center rounded-full p-0.5 text-[11px]">
                <button
                  type="button"
                  disabled={isSwitchingScope}
                  onClick={() => onSwitchScope('single')}
                  className={`rounded-full px-2.5 py-0.5 font-medium transition-colors ${
                    !analysis.is_playlist
                      ? 'bg-white/16 text-white'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  Single
                </button>
                <button
                  type="button"
                  disabled={isSwitchingScope}
                  onClick={() => onSwitchScope('playlist')}
                  className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 font-medium transition-colors ${
                    analysis.is_playlist
                      ? 'bg-white/16 text-white'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {isSwitchingScope && !analysis.is_playlist && (
                    <Loader2 className="h-3 w-3 animate-spin" />
                  )}
                  <span>Full Playlist</span>
                </button>
              </div>
            )}
          </div>

          <h2 className="font-display line-clamp-2 text-lg font-semibold leading-snug text-white sm:text-xl">
            {analysis.title}
          </h2>

          <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-slate-400">
            {analysis.uploader && (
              <span className="inline-flex items-center gap-1.5 truncate">
                <User className="h-3.5 w-3.5 text-slate-500" />
                <span className="truncate">{analysis.uploader}</span>
              </span>
            )}
            {durationText && (
              <span className="font-mono-num inline-flex items-center gap-1.5">
                <Clock className="h-3.5 w-3.5 text-slate-500" />
                <span>
                  {analysis.is_playlist ? `${durationText} total` : durationText}
                </span>
              </span>
            )}
          </div>
        </div>
      </div>

      {/* Subtle glass divider */}
      <div className="my-5 h-px w-full bg-gradient-to-r from-transparent via-white/12 to-transparent" />

      {/* Dynamic Quality Selector */}
      <QualitySelector
        formatMode={formatMode}
        onFormatModeChange={onFormatModeChange}
        videoQualities={analysis.video_qualities}
        audioQualities={analysis.audio_qualities}
        selectedQuality={selectedQuality}
        onSelectQuality={onSelectQuality}
        isPlaylist={analysis.is_playlist}
        isMusicPlatform={isMusic}
      />

      {/* Collapsible Playlist Items Drawer */}
      {analysis.is_playlist && analysis.entries.length > 0 && (
        <div className="mt-4">
          <PlaylistItemsDrawer
            entries={analysis.entries}
            selectedIndices={selectedIndices}
            onToggleIndex={onToggleIndex}
            onSelectAll={onSelectAll}
            onClearAll={onClearAll}
            isMusic={isMusic}
          />
        </div>
      )}

      {/* Primary Action Footer */}
      <div className="mt-6 flex flex-col-reverse gap-3 sm:flex-row sm:items-center sm:justify-between">
        <button
          type="button"
          onClick={onReset}
          disabled={isStartingDownload}
          className="glass-btn-secondary inline-flex items-center justify-center gap-2 rounded-xl px-4 py-3 text-sm font-medium text-slate-300"
        >
          <RotateCcw className="h-4 w-4" />
          <span>New Link</span>
        </button>

        <button
          type="button"
          onClick={onStartDownload}
          disabled={!canStart}
          className="glass-btn-primary inline-flex items-center justify-center gap-2.5 rounded-xl px-6 py-3 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-45"
        >
          {isStartingDownload ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              <span>Starting Download...</span>
            </>
          ) : (
            <>
              <Download className="h-4 w-4" />
              <span>
                Start Download
                {analysis.is_playlist
                  ? ` (${selectedIndices.length} • ${selectedLabel})`
                  : ` • ${selectedLabel}`}
              </span>
            </>
          )}
        </button>
      </div>
    </section>
  );
}

