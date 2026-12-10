import { useEffect, useState } from 'react';
import {
  AlertCircle,
  Check,
  Cookie,
  FileText,
  FolderOpen,
  Loader2,
  RotateCcw,
  Save,
  Settings,
  Trash2,
  X,
} from 'lucide-react';
import {
  browseCookiesFile,
  browseDownloadFolder,
  fetchSettings,
  updateSettings,
} from '../services/api';
import type { AppSettings } from '../types/media';

interface SettingsModalProps {
  open: boolean;
  onClose: () => void;
  onSettingsSaved: (updated: AppSettings) => void;
}

export function SettingsModal({ open, onClose, onSettingsSaved }: SettingsModalProps) {
  const [settings, setSettings] = useState<AppSettings | null>(null);
  const [downloadDir, setDownloadDir] = useState('');
  const [cookiesFile, setCookiesFile] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isBrowsingFolder, setIsBrowsingFolder] = useState(false);
  const [isBrowsingCookies, setIsBrowsingCookies] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [savedNotice, setSavedNotice] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;

    setError(null);
    setSavedNotice(false);
    setIsLoading(true);
    fetchSettings()
      .then((data) => {
        setSettings(data);
        setDownloadDir(data.download_dir);
        setCookiesFile(data.cookies_file);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'Unable to load settings.');
      })
      .finally(() => setIsLoading(false));

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  const isBusy = isLoading || isBrowsingFolder || isBrowsingCookies || isSaving;

  const hasChanges =
    settings !== null &&
    (downloadDir.trim() !== settings.download_dir ||
      (cookiesFile ?? null) !== (settings.cookies_file ?? null));

  const isCustomDownloadDir =
    settings !== null && downloadDir.trim() !== settings.default_download_dir;

  const handleBrowseFolder = async () => {
    setError(null);
    setSavedNotice(false);
    setIsBrowsingFolder(true);
    try {
      const selected = await browseDownloadFolder();
      if (selected) {
        setDownloadDir(selected);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not open folder picker.');
    } finally {
      setIsBrowsingFolder(false);
    }
  };

  const handleBrowseCookies = async () => {
    setError(null);
    setSavedNotice(false);
    setIsBrowsingCookies(true);
    try {
      const selected = await browseCookiesFile();
      if (selected) {
        setCookiesFile(selected);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not open file picker.');
    } finally {
      setIsBrowsingCookies(false);
    }
  };

  const handleResetDefaultFolder = () => {
    if (!settings) return;
    setError(null);
    setSavedNotice(false);
    setDownloadDir(settings.default_download_dir);
  };

  const handleClearCookies = () => {
    setError(null);
    setSavedNotice(false);
    setCookiesFile(null);
  };

  const handleSave = async () => {
    if (!settings) return;
    setError(null);
    setSavedNotice(false);
    setIsSaving(true);
    try {
      const updated = await updateSettings({
        download_dir: downloadDir.trim() || settings.default_download_dir,
        cookies_file: cookiesFile,
        clear_cookies: !cookiesFile,
      });
      setSettings(updated);
      setDownloadDir(updated.download_dir);
      setCookiesFile(updated.cookies_file);
      setSavedNotice(true);
      onSettingsSaved(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save settings.');
    } finally {
      setIsSaving(false);
    }
  };

  const cookiesStatus = (() => {
    if (!cookiesFile) {
      return {
        label: 'Optional',
        dotClass: 'bg-slate-400',
        pillClass: 'border-white/10 bg-white/5 text-slate-300',
      };
    }
    if (settings && cookiesFile === settings.cookies_file && !settings.cookies_file_exists) {
      return {
        label: 'File missing',
        dotClass: 'bg-amber-400',
        pillClass: 'border-amber-400/30 bg-amber-500/15 text-amber-200',
      };
    }
    return {
      label: 'Configured',
      dotClass: 'bg-emerald-400',
      pillClass: 'border-emerald-400/30 bg-emerald-500/15 text-emerald-200',
    };
  })();

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="settings-modal-title"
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
          aria-label="Close Settings dialog"
          className="absolute right-4 top-4 flex h-8 w-8 items-center justify-center rounded-xl text-slate-400 transition-colors hover:bg-white/10 hover:text-white"
        >
          <X className="h-4.5 w-4.5" />
        </button>

        {/* Modal Header */}
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-white/10 text-rose-300 ring-1 ring-white/15">
            <Settings className="h-5 w-5" />
          </span>
          <div>
            <h2
              id="settings-modal-title"
              className="font-display text-lg font-bold tracking-tight text-white"
            >
              Settings
            </h2>
            <p className="text-xs text-slate-400">
              Configure your download folder and YouTube cookies file
            </p>
          </div>
        </div>

        {isLoading && !settings ? (
          <div className="flex items-center justify-center py-12 text-sm text-slate-400">
            <Loader2 className="mr-2 h-4 w-4 animate-spin text-rose-400" />
            <span>Loading settings...</span>
          </div>
        ) : (
          <div className="mt-6 space-y-5">
            {/* Download Folder Setting */}
            <div className="glass-subtle rounded-2xl p-4">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <FolderOpen className="h-4 w-4 text-rose-300" />
                  <h3 className="text-sm font-semibold text-white">Download Folder</h3>
                </div>
                {isCustomDownloadDir && (
                  <button
                    type="button"
                    onClick={handleResetDefaultFolder}
                    disabled={isBusy}
                    className="inline-flex items-center gap-1 rounded-lg px-2 py-1 text-[11px] font-medium text-slate-400 transition-colors hover:bg-white/8 hover:text-slate-200 disabled:opacity-40"
                  >
                    <RotateCcw className="h-3 w-3" />
                    <span>Reset Default</span>
                  </button>
                )}
              </div>

              <p className="mt-1 text-xs text-slate-400">
                Videos, audio tracks, and playlist folders are saved here automatically.
              </p>

              <div className="mt-3 flex flex-col gap-2 sm:flex-row">
                <input
                  type="text"
                  value={downloadDir}
                  onChange={(e) => {
                    setDownloadDir(e.target.value);
                    setSavedNotice(false);
                  }}
                  disabled={isBusy}
                  aria-label="Download folder path"
                  className="font-mono-num w-full flex-1 rounded-xl border border-white/10 bg-black/30 px-3 py-2 text-xs text-slate-200 placeholder-slate-500 focus:border-rose-400/50 focus:outline-none disabled:opacity-60"
                />
                <button
                  type="button"
                  onClick={handleBrowseFolder}
                  disabled={isBusy}
                  className="glass-btn-secondary inline-flex shrink-0 items-center justify-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-medium text-slate-100 disabled:opacity-45"
                >
                  {isBrowsingFolder ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : (
                    <FolderOpen className="h-3.5 w-3.5 text-rose-300" />
                  )}
                  <span>Browse...</span>
                </button>
              </div>
            </div>

            {/* Cookies File Setting */}
            <div className="glass-subtle rounded-2xl p-4">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Cookie className="h-4 w-4 text-violet-300" />
                  <h3 className="text-sm font-semibold text-white">YouTube Cookies File</h3>
                </div>
                <span
                  className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${cookiesStatus.pillClass}`}
                >
                  <span className={`h-1.5 w-1.5 rounded-full ${cookiesStatus.dotClass}`} />
                  <span>{cookiesStatus.label}</span>
                </span>
              </div>

              <p className="mt-1 text-xs text-slate-400">
                Select an exported Netscape <span className="font-mono-num text-slate-300">cookies.txt</span> file from anywhere on your PC if YouTube asks for sign-in verification.
              </p>

              <div className="mt-3 flex flex-col gap-2 sm:flex-row">
                <div className="font-mono-num flex flex-1 items-center gap-2 overflow-hidden rounded-xl border border-white/10 bg-black/30 px-3 py-2 text-xs">
                  <FileText className="h-3.5 w-3.5 shrink-0 text-slate-500" />
                  <span
                    className={`truncate ${cookiesFile ? 'text-slate-200' : 'text-slate-500 italic'}`}
                    title={cookiesFile || undefined}
                  >
                    {cookiesFile || 'No cookies file selected'}
                  </span>
                </div>

                <div className="flex shrink-0 items-center gap-2">
                  <button
                    type="button"
                    onClick={handleBrowseCookies}
                    disabled={isBusy}
                    className="glass-btn-secondary inline-flex flex-1 items-center justify-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-medium text-slate-100 disabled:opacity-45 sm:flex-none"
                  >
                    {isBrowsingCookies ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <FileText className="h-3.5 w-3.5 text-violet-300" />
                    )}
                    <span>Select File...</span>
                  </button>

                  {cookiesFile && (
                    <button
                      type="button"
                      onClick={handleClearCookies}
                      disabled={isBusy}
                      title="Remove cookies file"
                      aria-label="Remove cookies file"
                      className="glass-btn-secondary inline-flex h-[34px] w-[34px] items-center justify-center rounded-xl text-slate-400 hover:border-rose-400/35 hover:bg-rose-500/15 hover:text-rose-200 disabled:opacity-45"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>
            </div>

            {error && (
              <div
                role="alert"
                className="flex items-start gap-2 rounded-2xl border border-rose-400/30 bg-rose-500/10 px-3.5 py-2.5 text-xs text-rose-200"
              >
                <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-rose-400" />
                <span>{error}</span>
              </div>
            )}

            {/* Config file location & Save action */}
            <div className="flex flex-col gap-3 pt-1 sm:flex-row sm:items-center sm:justify-between">
              {settings?.config_path && (
                <p
                  className="font-mono-num max-w-[260px] truncate text-[11px] text-slate-500"
                  title={settings.config_path}
                >
                  Config: {settings.config_path}
                </p>
              )}

              <div className="flex items-center justify-end gap-2.5">
                {savedNotice && (
                  <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-300">
                    <Check className="h-3.5 w-3.5" />
                    <span>Saved</span>
                  </span>
                )}
                <button
                  type="button"
                  onClick={handleSave}
                  disabled={isBusy || (!hasChanges && !savedNotice)}
                  className="glass-btn-primary inline-flex items-center gap-2 rounded-xl px-5 py-2.5 text-xs font-semibold text-white disabled:cursor-not-allowed disabled:opacity-45 sm:text-sm"
                >
                  {isSaving ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      <span>Saving...</span>
                    </>
                  ) : (
                    <>
                      <Save className="h-4 w-4" />
                      <span>Save Settings</span>
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

