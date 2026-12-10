import { useEffect, useRef, useState } from 'react';
import { AboutModal } from './components/AboutModal';
import { AmbientBackground } from './components/AmbientBackground';
import { DownloadProgressCard } from './components/DownloadProgressCard';
import { InfoModal } from './components/InfoModal';
import { MediaPreviewCard } from './components/MediaPreviewCard';
import { Navbar } from './components/Navbar';
import { SettingsModal } from './components/SettingsModal';
import { UrlInputCard } from './components/UrlInputCard';
import {
  analyzeMediaUrl,
  cancelDownloadJob,
  fetchSystemInfo,
  openDownloadFolder,
  startDownloadJob,
  subscribeDownloadEvents,
} from './services/api';
import type {
  AnalyzeResponse,
  AnalyzeScope,
  DownloadProgressEvent,
  FormatMode,
  SystemInfo,
} from './types/media';

function pickDefaultQuality(result: AnalyzeResponse, mode: FormatMode): string {
  if (mode === 'audio') {
    return result.audio_qualities[0]?.id ?? '320kbps';
  }
  const preferred = result.video_qualities.find((q) => q.height === 1080);
  return preferred?.id ?? result.video_qualities[0]?.id ?? '720p';
}

export default function App() {
  const [url, setUrl] = useState('');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isSwitchingScope, setIsSwitchingScope] = useState(false);
  const [isStartingDownload, setIsStartingDownload] = useState(false);
  const [isCancelling, setIsCancelling] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);
  const [formatMode, setFormatMode] = useState<FormatMode>('video');
  const [selectedQuality, setSelectedQuality] = useState('');
  const [selectedIndices, setSelectedIndices] = useState<number[]>([]);
  const [progress, setProgress] = useState<DownloadProgressEvent | null>(null);

  const [systemInfo, setSystemInfo] = useState<SystemInfo | null>(null);
  const [showSettings, setShowSettings] = useState(false);
  const [showAbout, setShowAbout] = useState(false);
  const [showInfo, setShowInfo] = useState(false);

  const unsubscribeRef = useRef<(() => void) | null>(null);

  const refreshSystemInfo = () => {
    fetchSystemInfo()
      .then(setSystemInfo)
      .catch(() => undefined);
  };

  useEffect(() => {
    refreshSystemInfo();

    return () => {
      unsubscribeRef.current?.();
    };
  }, []);

  const cleanupStream = () => {
    unsubscribeRef.current?.();
    unsubscribeRef.current = null;
  };

  const applyAnalysis = (result: AnalyzeResponse) => {
    setAnalysis(result);
    setFormatMode(result.default_mode);
    setSelectedQuality(pickDefaultQuality(result, result.default_mode));
    setSelectedIndices(result.entries.map((entry) => entry.index));
  };

  const handleAnalyze = async (scope: AnalyzeScope = 'auto') => {
    if (!url.trim()) return;
    setError(null);
    if (scope === 'auto') {
      setIsAnalyzing(true);
    } else {
      setIsSwitchingScope(true);
    }
    try {
      const result = await analyzeMediaUrl(url.trim(), scope);
      applyAnalysis(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to analyze this link.');
    } finally {
      setIsAnalyzing(false);
      setIsSwitchingScope(false);
    }
  };

  const handleFormatModeChange = (mode: FormatMode) => {
    setFormatMode(mode);
    if (analysis) {
      setSelectedQuality(pickDefaultQuality(analysis, mode));
    }
  };

  const handleToggleIndex = (index: number) => {
    setSelectedIndices((prev) =>
      prev.includes(index)
        ? prev.filter((item) => item !== index)
        : [...prev, index].sort((a, b) => a - b),
    );
  };

  const handleStartDownload = async () => {
    if (!analysis || !selectedQuality) return;
    setError(null);
    setIsStartingDownload(true);
    setIsCancelling(false);
    cleanupStream();

    try {
      const targetUrl = analysis.is_playlist
        ? analysis.playlist_url || analysis.normalized_url
        : analysis.single_url || analysis.normalized_url;

      const { job_id } = await startDownloadJob({
        url: targetUrl,
        format_type: formatMode,
        quality: selectedQuality,
        is_playlist: analysis.is_playlist,
        media_kind: analysis.media_kind,
        title: analysis.title,
        selected_indices: analysis.is_playlist ? selectedIndices : undefined,
      });

      setProgress({
        job_id,
        status: 'queued',
        phase: 'Preparing download...',
        is_playlist: analysis.is_playlist,
        media_kind: analysis.media_kind,
        playlist_title: analysis.is_playlist ? analysis.title : null,
        playlist_total: analysis.is_playlist ? selectedIndices.length : 1,
        playlist_index: 1,
        current_title: analysis.title,
        percent: 0,
        overall_percent: 0,
        downloaded_bytes: 0,
        total_bytes: null,
        speed_bytes_per_sec: null,
        eta_seconds: null,
        output_dir: null,
        output_path: null,
        output_filename: null,
        final_size_bytes: null,
        completed_count: 0,
        failed_count: 0,
        skipped_items: [],
        error_message: null,
      });

      unsubscribeRef.current = subscribeDownloadEvents(
        job_id,
        (event) => {
          setProgress(event);
          if (
            event.status === 'completed' ||
            event.status === 'cancelled' ||
            event.status === 'error'
          ) {
            setIsCancelling(false);
          }
        },
        () => {
          setProgress((prev) =>
            prev
              ? {
                  ...prev,
                  status: 'error',
                  phase: 'Connection interrupted',
                  error_message: 'Lost connection to the local download service.',
                }
              : null,
          );
        },
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to start download.');
    } finally {
      setIsStartingDownload(false);
    }
  };

  const handleCancelDownload = async () => {
    if (!progress) return;
    setIsCancelling(true);
    try {
      await cancelDownloadJob(progress.job_id);
    } catch {
      setIsCancelling(false);
    }
  };

  const handleOpenFolder = async () => {
    if (!progress) return;
    try {
      await openDownloadFolder(progress.job_id);
    } catch {
      // Non-blocking
    }
  };

  const handleBackToSelection = () => {
    cleanupStream();
    setProgress(null);
    setIsCancelling(false);
  };

  const handleReset = () => {
    cleanupStream();
    setUrl('');
    setAnalysis(null);
    setProgress(null);
    setError(null);
    setSelectedQuality('');
    setSelectedIndices([]);
    setIsCancelling(false);
  };

  return (
    <div className="relative flex min-h-screen flex-col">
      <AmbientBackground />
      <Navbar
        onOpenSettings={() => setShowSettings(true)}
        onOpenInfo={() => setShowInfo(true)}
        onOpenAbout={() => setShowAbout(true)}
        onResetHome={handleReset}
      />

      <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col items-center justify-center px-4 py-10 sm:px-6">
        {progress ? (
          <DownloadProgressCard
            progress={progress}
            thumbnail={analysis?.thumbnail ?? null}
            formatMode={formatMode}
            selectedQuality={selectedQuality}
            onCancel={handleCancelDownload}
            isCancelling={isCancelling}
            onOpenFolder={handleOpenFolder}
            onBackToSelection={handleBackToSelection}
            onDownloadAnother={handleReset}
          />
        ) : (
          <>
            <UrlInputCard
              url={url}
              onUrlChange={(value) => {
                setUrl(value);
                if (error) setError(null);
              }}
              onSubmit={() => handleAnalyze('auto')}
              isAnalyzing={isAnalyzing}
              error={error}
              compact={Boolean(analysis)}
            />

            {analysis && (
              <MediaPreviewCard
                analysis={analysis}
                formatMode={formatMode}
                onFormatModeChange={handleFormatModeChange}
                selectedQuality={selectedQuality}
                onSelectQuality={setSelectedQuality}
                selectedIndices={selectedIndices}
                onToggleIndex={handleToggleIndex}
                onSelectAll={() => setSelectedIndices(analysis.entries.map((e) => e.index))}
                onClearAll={() => setSelectedIndices([])}
                onSwitchScope={(scope) => handleAnalyze(scope)}
                isSwitchingScope={isSwitchingScope}
                onStartDownload={handleStartDownload}
                isStartingDownload={isStartingDownload}
                onReset={handleReset}
              />
            )}
          </>
        )}
      </main>

      <footer className="pb-6 pt-2 text-center text-xs text-slate-500">
        <button
          type="button"
          onClick={() => setShowAbout(true)}
          className="transition-colors hover:text-slate-300"
        >
          YTDown v{systemInfo?.version ?? '1.0.0'} • Crafted by{' '}
          <span className="text-slate-400">
            {systemInfo?.developer.name ?? 'Janindu Malshan'}
          </span>
        </button>
      </footer>

      <SettingsModal
        open={showSettings}
        onClose={() => setShowSettings(false)}
        onSettingsSaved={() => refreshSystemInfo()}
      />
      <AboutModal open={showAbout} onClose={() => setShowAbout(false)} systemInfo={systemInfo} />
      <InfoModal open={showInfo} onClose={() => setShowInfo(false)} />
    </div>
  );
}
