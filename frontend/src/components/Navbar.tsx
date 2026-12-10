import { ArrowDownToLine, HelpCircle, Info, Settings } from 'lucide-react';

interface NavbarProps {
  onOpenSettings: () => void;
  onOpenInfo: () => void;
  onOpenAbout: () => void;
  onResetHome: () => void;
}

export function Navbar({
  onOpenSettings,
  onOpenInfo,
  onOpenAbout,
  onResetHome,
}: NavbarProps) {
  return (
    <header className="sticky top-0 z-30 mx-auto w-full max-w-4xl px-4 pt-5 sm:px-6">
      <nav className="glass-nav flex items-center justify-between rounded-2xl px-4 py-2.5 sm:px-5">
        <button
          type="button"
          onClick={onResetHome}
          className="group flex items-center gap-2.5 rounded-xl pr-2 text-left transition-opacity hover:opacity-95 focus:outline-none"
          title="Return to home"
        >
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-rose-500 via-pink-500 to-violet-600 shadow-lg shadow-rose-500/25 ring-1 ring-white/25 transition-transform duration-200 group-hover:scale-105">
            <ArrowDownToLine className="h-4.5 w-4.5 text-white" strokeWidth={2.4} />
          </span>
          <div className="flex items-baseline gap-2">
            <span className="font-display text-lg font-bold tracking-tight text-white">
              YTDown
            </span>
            <span className="hidden rounded-full border border-white/12 bg-white/6 px-2 py-0.5 text-[10px] font-medium tracking-wide text-slate-300 sm:inline-block">
              v1.0
            </span>
          </div>
        </button>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onOpenSettings}
            className="glass-btn-secondary inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-xs font-medium text-slate-200 sm:px-3.5 sm:text-sm"
          >
            <Settings className="h-4 w-4 text-violet-300" />
            <span>Settings</span>
          </button>
          <button
            type="button"
            onClick={onOpenInfo}
            className="glass-btn-secondary inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-xs font-medium text-slate-200 sm:px-3.5 sm:text-sm"
          >
            <HelpCircle className="h-4 w-4 text-slate-300" />
            <span>Guide</span>
          </button>
          <button
            type="button"
            onClick={onOpenAbout}
            className="glass-btn-secondary inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-xs font-medium text-slate-200 sm:px-3.5 sm:text-sm"
          >
            <Info className="h-4 w-4 text-rose-300" />
            <span>About</span>
          </button>
        </div>
      </nav>
    </header>
  );
}
