import { useEffect } from 'react';
import { Film, ListMusic, ListVideo, Music2, Sparkles, X } from 'lucide-react';

interface InfoModalProps {
  open: boolean;
  onClose: () => void;
}

const SUPPORTED_SOURCES = [
  { icon: Film, label: 'YouTube Videos & Shorts', detail: '144p up to 4K UHD (MP4)' },
  { icon: ListVideo, label: 'YouTube Playlists', detail: 'Batch queue with 1-of-N tracking' },
  { icon: Music2, label: 'YouTube Music Songs', detail: 'MP3 128 / 192 / 256 / 320 kbps' },
  { icon: ListMusic, label: 'YT Music Playlists & Albums', detail: 'MP3 with tags & cover art' },
];

const STEPS = [
  {
    step: '01',
    title: 'Paste any link',
    body: 'Drop a YouTube video, Shorts, playlist, or YouTube Music URL into the single input box and click Download.',
  },
  {
    step: '02',
    title: 'Auto-detect & select quality',
    body: 'YTDown automatically identifies the source and reveals only the relevant video resolutions or MP3 bitrates.',
  },
  {
    step: '03',
    title: 'Track live progress & customize paths',
    body: 'Monitor live file size, speed, ETA, and playlist progress (1 of N). Use Settings anytime to pick your download folder or cookies.txt via Windows Explorer.',
  },
];

export function InfoModal({ open, onClose }: InfoModalProps) {
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="info-modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-4 backdrop-blur-md"
      onClick={onClose}
    >
      <div
        className="glass-modal animate-glass-reveal relative w-full max-w-lg rounded-3xl p-6 sm:p-7"
        onClick={(e) => e.stopPropagation()}
      >
        <button
          type="button"
          onClick={onClose}
          aria-label="Close Guide dialog"
          className="absolute right-4 top-4 flex h-8 w-8 items-center justify-center rounded-xl text-slate-400 transition-colors hover:bg-white/10 hover:text-white"
        >
          <X className="h-4.5 w-4.5" />
        </button>

        <div className="flex items-center gap-2.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-white/10 text-rose-300 ring-1 ring-white/15">
            <Sparkles className="h-4.5 w-4.5" />
          </span>
          <div>
            <h2
              id="info-modal-title"
              className="font-display text-lg font-bold tracking-tight text-white"
            >
              How YTDown Works
            </h2>
            <p className="text-xs text-slate-400">Minimalist 3-step media workflow</p>
          </div>
        </div>

        <ol className="mt-5 space-y-3">
          {STEPS.map((item) => (
            <li
              key={item.step}
              className="glass-subtle flex items-start gap-3.5 rounded-2xl p-3.5"
            >
              <span className="font-mono-num flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-rose-500/15 text-xs font-semibold text-rose-200 ring-1 ring-rose-400/25">
                {item.step}
              </span>
              <div>
                <h3 className="text-sm font-semibold text-white">{item.title}</h3>
                <p className="mt-0.5 text-xs leading-relaxed text-slate-400">{item.body}</p>
              </div>
            </li>
          ))}
        </ol>

        <div className="mt-5">
          <p className="mb-2.5 text-[11px] font-semibold uppercase tracking-widest text-slate-400">
            Supported Sources
          </p>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {SUPPORTED_SOURCES.map(({ icon: Icon, label, detail }) => (
              <div
                key={label}
                className="glass-subtle flex items-start gap-2.5 rounded-2xl px-3 py-2.5"
              >
                <Icon className="mt-0.5 h-4 w-4 shrink-0 text-violet-300" />
                <div className="min-w-0">
                  <p className="text-xs font-semibold text-slate-100">{label}</p>
                  <p className="text-[11px] text-slate-400">{detail}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

