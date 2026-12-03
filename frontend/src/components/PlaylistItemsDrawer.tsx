import { useState } from 'react';
import { CheckSquare, ChevronDown, ChevronUp, ListChecks, Square } from 'lucide-react';
import type { PlaylistEntry } from '../types/media';
import { formatDuration } from '../utils/formatters';

interface PlaylistItemsDrawerProps {
  entries: PlaylistEntry[];
  selectedIndices: number[];
  onToggleIndex: (index: number) => void;
  onSelectAll: () => void;
  onClearAll: () => void;
  isMusic: boolean;
}

export function PlaylistItemsDrawer({
  entries,
  selectedIndices,
  onToggleIndex,
  onSelectAll,
  onClearAll,
  isMusic,
}: PlaylistItemsDrawerProps) {
  const [expanded, setExpanded] = useState(false);
  const selectedSet = new Set(selectedIndices);
  const unit = isMusic ? (entries.length === 1 ? 'song' : 'songs') : entries.length === 1 ? 'video' : 'videos';

  return (
    <div className="glass-subtle overflow-hidden rounded-2xl">
      <button
        type="button"
        onClick={() => setExpanded((prev) => !prev)}
        className="flex w-full items-center justify-between px-4 py-3 text-left transition-colors hover:bg-white/5"
      >
        <div className="flex items-center gap-2.5 text-xs sm:text-sm">
          <ListChecks className="h-4 w-4 text-rose-300" />
          <span className="font-medium text-slate-200">
            Playlist contains{' '}
            <span className="font-mono-num text-white">{entries.length}</span> {unit}
          </span>
          <span className="rounded-full bg-white/8 px-2 py-0.5 font-mono-num text-[11px] text-slate-300">
            {selectedIndices.length} selected
          </span>
        </div>

        <span className="inline-flex items-center gap-1 text-xs font-medium text-slate-400">
          <span>{expanded ? 'Hide list' : 'View items'}</span>
          {expanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </span>
      </button>

      {expanded && (
        <div className="border-t border-white/8 px-3 pb-3 pt-2.5">
          <div className="mb-2 flex items-center justify-end gap-2 px-1 text-xs">
            <button
              type="button"
              onClick={onSelectAll}
              className="text-slate-300 transition-colors hover:text-white"
            >
              Select all
            </button>
            <span className="text-slate-600">•</span>
            <button
              type="button"
              onClick={onClearAll}
              className="text-slate-400 transition-colors hover:text-slate-200"
            >
              Clear
            </button>
          </div>

          <ul className="glass-scroll max-h-56 space-y-1 overflow-y-auto pr-1">
            {entries.map((entry) => {
              const checked = selectedSet.has(entry.index);
              return (
                <li key={`${entry.id}-${entry.index}`}>
                  <button
                    type="button"
                    onClick={() => onToggleIndex(entry.index)}
                    className={`flex w-full items-center gap-3 rounded-xl px-2.5 py-2 text-left transition-colors ${
                      checked ? 'bg-white/[0.06] text-slate-100' : 'text-slate-400 hover:bg-white/[0.03]'
                    }`}
                  >
                    {checked ? (
                      <CheckSquare className="h-4 w-4 shrink-0 text-rose-400" />
                    ) : (
                      <Square className="h-4 w-4 shrink-0 text-slate-600" />
                    )}

                    <span className="font-mono-num w-6 shrink-0 text-xs text-slate-500">
                      {entry.index.toString().padStart(2, '0')}
                    </span>

                    {entry.thumbnail && (
                      <img
                        src={entry.thumbnail}
                        alt=""
                        loading="lazy"
                        className="h-8 w-12 shrink-0 rounded-md object-cover ring-1 ring-white/10"
                      />
                    )}

                    <div className="min-w-0 flex-1">
                      <p className="truncate text-xs font-medium sm:text-sm">{entry.title}</p>
                      {entry.artist && (
                        <p className="truncate text-[11px] text-slate-400">{entry.artist}</p>
                      )}
                    </div>

                    {entry.duration && (
                      <span className="font-mono-num shrink-0 text-[11px] text-slate-400">
                        {formatDuration(entry.duration)}
                      </span>
                    )}
                  </button>
                </li>
              );
            })}
          </ul>
        </div>
      )}
    </div>
  );
}

