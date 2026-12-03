import { type FormEvent, useRef } from 'react';
import { AlertCircle, ClipboardPaste, Download, Link2, Loader2, X } from 'lucide-react';

interface UrlInputCardProps {
  url: string;
  onUrlChange: (value: string) => void;
  onSubmit: () => void;
  isAnalyzing: boolean;
  error: string | null;
  compact?: boolean;
}

export function UrlInputCard({
  url,
  onUrlChange,
  onSubmit,
  isAnalyzing,
  error,
  compact = false,
}: UrlInputCardProps) {
  const inputRef = useRef<HTMLInputElement>(null);

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    if (!url.trim() || isAnalyzing) return;
    onSubmit();
  };

  const handlePasteClipboard = async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text) {
        onUrlChange(text.trim());
        inputRef.current?.focus();
      }
    } catch {
      inputRef.current?.focus();
    }
  };

  const handleClear = () => {
    onUrlChange('');
    inputRef.current?.focus();
  };

  return (
    <section className="mx-auto w-full max-w-2xl">
      {!compact && (
        <div className="mb-8 text-center animate-glass-reveal">
          <h1 className="font-display bg-gradient-to-b from-white via-white to-slate-300/80 bg-clip-text pb-1 text-3xl font-bold leading-[1.2] tracking-tight text-transparent sm:text-5xl sm:leading-[1.18]">
            Download YouTube,
            <span className="block bg-gradient-to-r from-rose-400 via-pink-300 to-violet-300 bg-clip-text pb-1.5 leading-[1.22] text-transparent">
              beautifully simplified.
            </span>
          </h1>
          <p className="mx-auto mt-2 max-w-md text-sm leading-relaxed text-slate-400 sm:text-base">
            Paste any YouTube video, playlist, or YouTube Music link to automatically detect
            available qualities.
          </p>
        </div>
      )}

      <form onSubmit={handleSubmit} className="w-full">
        <div className="glass-input-shell flex flex-col gap-2 rounded-2xl p-2 sm:flex-row sm:items-center">
          <div className="flex flex-1 items-center gap-2.5 pl-3 pr-1">
            <Link2 className="h-4.5 w-4.5 shrink-0 text-slate-400" />
            <input
              ref={inputRef}
              type="url"
              inputMode="url"
              autoComplete="off"
              spellCheck={false}
              value={url}
              onChange={(e) => onUrlChange(e.target.value)}
              disabled={isAnalyzing}
              placeholder="Paste a YouTube or YouTube Music URL..."
              aria-label="YouTube or YouTube Music URL"
              className="w-full bg-transparent py-2.5 text-sm text-white placeholder-slate-500 focus:outline-none disabled:opacity-60 sm:text-[15px]"
            />

            {url ? (
              <button
                type="button"
                onClick={handleClear}
                disabled={isAnalyzing}
                aria-label="Clear link"
                className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-slate-400 transition-colors hover:bg-white/10 hover:text-white disabled:opacity-40"
              >
                <X className="h-4 w-4" />
              </button>
            ) : (
              <button
                type="button"
                onClick={handlePasteClipboard}
                disabled={isAnalyzing}
                title="Paste from clipboard"
                aria-label="Paste from clipboard"
                className="flex h-8 shrink-0 items-center gap-1.5 rounded-lg px-2.5 text-xs font-medium text-slate-400 transition-colors hover:bg-white/10 hover:text-slate-100 disabled:opacity-40"
              >
                <ClipboardPaste className="h-3.5 w-3.5" />
                <span className="hidden sm:inline">Paste</span>
              </button>
            )}
          </div>

          <button
            type="submit"
            disabled={!url.trim() || isAnalyzing}
            className="glass-btn-primary inline-flex shrink-0 items-center justify-center gap-2 rounded-xl px-5 py-3 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-45 sm:px-6"
          >
            {isAnalyzing ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>Detecting...</span>
              </>
            ) : (
              <>
                <Download className="h-4 w-4" />
                <span>Download</span>
              </>
            )}
          </button>
        </div>
      </form>

      {error && (
        <div
          role="alert"
          className="animate-glass-reveal mt-3.5 flex items-start gap-2.5 rounded-2xl border border-rose-400/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-200 backdrop-blur-xl"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
          <span>{error}</span>
        </div>
      )}
    </section>
  );
}

