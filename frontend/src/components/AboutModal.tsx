import { type MouseEvent, useEffect } from 'react';
import {
  ArrowDownToLine,
  CheckCircle2,
  Cookie,
  ExternalLink,
  Folder,
  Github,
  Linkedin,
  Mail,
  X,
} from 'lucide-react';
import { openExternalUrl } from '../services/api';
import type { SystemInfo } from '../types/media';

interface AboutModalProps {
  open: boolean;
  onClose: () => void;
  systemInfo: SystemInfo | null;
}

const FALLBACK_DEVELOPER = {
  name: 'Janindu Malshan',
  github: 'https://github.com/imjanindu',
  linkedin: 'https://linkedin.com/in/imjanindu',
  email: 'janindumalshan123@gmail.com',
  repository: 'https://github.com/ImJanindu/YTDown',
};

export function AboutModal({ open, onClose, systemInfo }: AboutModalProps) {
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  const dev = systemInfo?.developer ?? FALLBACK_DEVELOPER;
  const version = systemInfo?.version ?? '1.0.0';
  const description =
    systemInfo?.description ??
    'A sleek, minimalist desktop media downloader for YouTube videos, Shorts, playlists, and YouTube Music tracks & playlists.';

  const handleExternalClick = (url: string) => (event: MouseEvent<HTMLAnchorElement>) => {
    if (systemInfo?.is_desktop) {
      event.preventDefault();
      openExternalUrl(url).catch(() => undefined);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="about-modal-title"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 p-4 backdrop-blur-md"
      onClick={onClose}
    >
      <div
        className="glass-modal animate-glass-reveal relative w-full max-w-md rounded-3xl p-6 sm:p-7"
        onClick={(e) => e.stopPropagation()}
      >
        <button
          type="button"
          onClick={onClose}
          aria-label="Close About dialog"
          className="absolute right-4 top-4 flex h-8 w-8 items-center justify-center rounded-xl text-slate-400 transition-colors hover:bg-white/10 hover:text-white"
        >
          <X className="h-4.5 w-4.5" />
        </button>

        {/* App Identity */}
        <div className="flex items-center gap-3.5">
          <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-rose-500 via-pink-500 to-violet-600 shadow-lg shadow-rose-500/25 ring-1 ring-white/25">
            <ArrowDownToLine className="h-6 w-6 text-white" strokeWidth={2.4} />
          </span>
          <div>
            <div className="flex items-center gap-2">
              <h2
                id="about-modal-title"
                className="font-display text-xl font-bold tracking-tight text-white"
              >
                {systemInfo?.app_name ?? 'YTDown'}
              </h2>
              <span className="font-mono-num rounded-full border border-rose-400/30 bg-rose-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-rose-200">
                v{version}
              </span>
            </div>
            <p className="text-xs text-slate-400">
              {systemInfo?.license ?? 'MIT'} License •{' '}
              {systemInfo?.is_desktop ? 'Windows Desktop App' : 'Minimalist Media Downloader'}
            </p>
          </div>
        </div>

        <p className="mt-4 text-sm leading-relaxed text-slate-300">{description}</p>

        <div className="my-5 h-px w-full bg-gradient-to-r from-transparent via-white/12 to-transparent" />

        {/* Developer Profile & Social Links */}
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-widest text-slate-400">
            Developer
          </p>
          <div className="mt-2 flex items-center justify-between gap-2">
            <div>
              <p className="font-display text-base font-semibold text-white">{dev.name}</p>
              <p className="text-xs text-slate-400">Software Engineer &amp; Creator of YTDown</p>
            </div>
            <a
              href={dev.repository}
              target="_blank"
              rel="noreferrer"
              onClick={handleExternalClick(dev.repository)}
              className="glass-btn-secondary inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-medium text-slate-200"
            >
              <span>Source</span>
              <ExternalLink className="h-3 w-3 text-slate-400" />
            </a>
          </div>

          <div className="mt-4 grid grid-cols-1 gap-2 sm:grid-cols-2">
            <a
              href={dev.github}
              target="_blank"
              rel="noreferrer"
              onClick={handleExternalClick(dev.github)}
              className="glass-option flex items-center gap-2.5 rounded-2xl px-3.5 py-2.5 text-xs text-slate-200"
            >
              <Github className="h-4 w-4 shrink-0 text-white" />
              <div className="min-w-0">
                <div className="font-semibold text-white">GitHub</div>
                <div className="truncate text-[11px] text-slate-400">github.com/imjanindu</div>
              </div>
            </a>

            <a
              href={dev.linkedin}
              target="_blank"
              rel="noreferrer"
              onClick={handleExternalClick(dev.linkedin)}
              className="glass-option flex items-center gap-2.5 rounded-2xl px-3.5 py-2.5 text-xs text-slate-200"
            >
              <Linkedin className="h-4 w-4 shrink-0 text-sky-400" />
              <div className="min-w-0">
                <div className="font-semibold text-white">LinkedIn</div>
                <div className="truncate text-[11px] text-slate-400">in/imjanindu</div>
              </div>
            </a>

            <a
              href={`mailto:${dev.email}`}
              onClick={handleExternalClick(`mailto:${dev.email}`)}
              className="glass-option flex items-center gap-2.5 rounded-2xl px-3.5 py-2.5 text-xs text-slate-200 sm:col-span-2"
            >
              <Mail className="h-4 w-4 shrink-0 text-rose-300" />
              <div className="min-w-0">
                <div className="font-semibold text-white">Email</div>
                <div className="truncate text-[11px] text-slate-400">{dev.email}</div>
              </div>
            </a>
          </div>
        </div>

        {/* Subtle Runtime Diagnostics */}
        {systemInfo && (
          <div className="glass-subtle mt-5 space-y-2 rounded-2xl px-3.5 py-3 text-[11px] text-slate-400">
            <div className="flex items-center justify-between gap-2">
              <span>Media Engine</span>
              <span className="font-mono-num text-slate-200">
                yt-dlp {systemInfo.yt_dlp_version}
              </span>
            </div>
            <div className="flex items-center justify-between gap-2">
              <span>FFmpeg Transcoder</span>
              <span
                className={`inline-flex items-center gap-1 font-medium ${
                  systemInfo.ffmpeg_available ? 'text-emerald-300' : 'text-amber-300'
                }`}
              >
                <CheckCircle2 className="h-3.5 w-3.5" />
                <span>{systemInfo.ffmpeg_available ? 'Ready' : 'Not detected'}</span>
              </span>
            </div>
            <div className="flex items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1">
                <Cookie className="h-3 w-3" />
                <span>Cookies</span>
              </span>
              <span
                className={
                  systemInfo.cookies_configured
                    ? 'font-medium text-emerald-300'
                    : 'text-slate-400'
                }
              >
                {systemInfo.cookies_configured ? 'Active' : 'Not set'}
              </span>
            </div>
            <div className="flex items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1">
                <Folder className="h-3 w-3" />
                <span>Downloads</span>
              </span>
              <span
                className="font-mono-num max-w-[220px] truncate text-slate-300"
                title={systemInfo.download_dir}
              >
                {systemInfo.download_dir}
              </span>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
