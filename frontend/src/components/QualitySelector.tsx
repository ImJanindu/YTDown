import { Check, Film, Music2 } from 'lucide-react';
import type {
  AudioQualityOption,
  FormatMode,
  VideoQualityOption,
} from '../types/media';
import { formatBytes } from '../utils/formatters';

interface QualitySelectorProps {
  formatMode: FormatMode;
  onFormatModeChange: (mode: FormatMode) => void;
  videoQualities: VideoQualityOption[];
  audioQualities: AudioQualityOption[];
  selectedQuality: string;
  onSelectQuality: (qualityId: string) => void;
  isPlaylist: boolean;
  isMusicPlatform: boolean;
}

export function QualitySelector({
  formatMode,
  onFormatModeChange,
  videoQualities,
  audioQualities,
  selectedQuality,
  onSelectQuality,
  isPlaylist,
  isMusicPlatform,
}: QualitySelectorProps) {
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="font-display text-sm font-semibold tracking-wide text-slate-100">
            {formatMode === 'audio' ? 'Select MP3 Audio Quality' : 'Select Video Resolution'}
          </h3>
          <p className="mt-0.5 text-xs text-slate-400">
            {formatMode === 'audio'
              ? isPlaylist
                ? 'Applied to every track in this playlist with embedded artwork & tags.'
                : 'High-fidelity MP3 audio with metadata and cover art.'
              : isPlaylist
                ? 'Downloads the best available stream up to your chosen resolution.'
                : 'Dynamically detected resolutions available for this video.'}
          </p>
        </div>

        {/* Clean segmented format toggle */}
        <div
          role="tablist"
          aria-label="Download format"
          className="glass-subtle inline-flex rounded-xl p-1"
        >
          {!isMusicPlatform && (
            <button
              type="button"
              role="tab"
              aria-selected={formatMode === 'video'}
              onClick={() => onFormatModeChange('video')}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-all ${
                formatMode === 'video'
                  ? 'bg-white/14 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Film className="h-3.5 w-3.5" />
              <span>Video</span>
            </button>
          )}
          <button
            type="button"
            role="tab"
            aria-selected={formatMode === 'audio'}
            onClick={() => onFormatModeChange('audio')}
            className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-all ${
              formatMode === 'audio'
                ? 'bg-white/14 text-white shadow-sm'
                : 'text-slate-400 hover:text-slate-200'
            }`}
          >
            <Music2 className="h-3.5 w-3.5" />
            <span>MP3 Audio</span>
          </button>
          {isMusicPlatform && (
            <button
              type="button"
              role="tab"
              aria-selected={formatMode === 'video'}
              onClick={() => onFormatModeChange('video')}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-all ${
                formatMode === 'video'
                  ? 'bg-white/14 text-white shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <Film className="h-3.5 w-3.5" />
              <span>Video</span>
            </button>
          )}
        </div>
      </div>

      {formatMode === 'audio' ? (
        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4">
          {audioQualities.map((opt) => {
            const isSelected = selectedQuality === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                onClick={() => onSelectQuality(opt.id)}
                className={`group relative flex flex-col items-start rounded-2xl p-3.5 text-left ${
                  isSelected ? 'glass-option-selected' : 'glass-option'
                }`}
              >
                <div className="flex w-full items-center justify-between gap-1">
                  <span className="font-mono-num text-base font-semibold text-white">
                    {opt.bitrate_kbps}
                    <span className="ml-1 text-xs font-normal text-slate-300">kbps</span>
                  </span>
                  {isSelected && (
                    <span className="flex h-5 w-5 items-center justify-center rounded-full bg-rose-500 text-white">
                      <Check className="h-3 w-3" strokeWidth={3} />
                    </span>
                  )}
                </div>

                <div className="mt-2 flex w-full items-center justify-between gap-2 text-[11px]">
                  <span className="rounded-md bg-white/8 px-1.5 py-0.5 font-medium text-slate-300">
                    {opt.badge || 'MP3'}
                  </span>
                  <span className="font-mono-num text-slate-400">
                    {opt.estimated_size_bytes ? `~${formatBytes(opt.estimated_size_bytes)}` : 'MP3'}
                  </span>
                </div>
              </button>
            );
          })}
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-3">
          {videoQualities.map((opt) => {
            const isSelected = selectedQuality === opt.id;
            return (
              <button
                key={opt.id}
                type="button"
                onClick={() => onSelectQuality(opt.id)}
                className={`group relative flex flex-col items-start rounded-2xl p-3.5 text-left ${
                  isSelected ? 'glass-option-selected' : 'glass-option'
                }`}
              >
                <div className="flex w-full items-center justify-between gap-1">
                  <div className="flex items-baseline gap-1.5">
                    <span className="font-mono-num text-base font-semibold text-white">
                      {opt.label}
                    </span>
                    {opt.badge && (
                      <span className="rounded-md bg-white/10 px-1.5 py-0.5 text-[10px] font-medium text-rose-200">
                        {opt.badge}
                      </span>
                    )}
                  </div>
                  {isSelected && (
                    <span className="flex h-5 w-5 items-center justify-center rounded-full bg-rose-500 text-white">
                      <Check className="h-3 w-3" strokeWidth={3} />
                    </span>
                  )}
                </div>

                <div className="mt-2 flex w-full items-center justify-between text-[11px] text-slate-400">
                  <span className="uppercase tracking-wider">{opt.ext}</span>
                  <span className="font-mono-num">
                    {opt.estimated_size_bytes
                      ? `~${formatBytes(opt.estimated_size_bytes)}`
                      : 'Auto size'}
                  </span>
                </div>
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}

