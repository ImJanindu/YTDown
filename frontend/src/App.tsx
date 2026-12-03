import { useState } from 'react';
import { AmbientBackground } from './components/AmbientBackground';
import { MediaPreviewCard } from './components/MediaPreviewCard';
import { Navbar } from './components/Navbar';
import { UrlInputCard } from './components/UrlInputCard';
import { analyzeMediaUrl } from './services/api';
import type { AnalyzeResponse, AnalyzeScope, FormatMode } from './types/media';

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
  const [error, setError] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);
  const [formatMode, setFormatMode] = useState<FormatMode>('video');
  const [selectedQuality, setSelectedQuality] = useState('');
  const [selectedIndices, setSelectedIndices] = useState<number[]>([]);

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
      prev.includes(index) ? prev.filter((item) => item !== index) : [...prev, index].sort((a, b) => a - b),
    );
  };

  const handleReset = () => {
    setUrl('');
    setAnalysis(null);
    setError(null);
    setSelectedQuality('');
    setSelectedIndices([]);
  };

  return (
    <div className="relative flex min-h-screen flex-col">
      <AmbientBackground />
      <Navbar
        onOpenInfo={() => undefined}
        onOpenAbout={() => undefined}
        onResetHome={handleReset}
      />
      <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col items-center justify-center px-4 py-10 sm:px-6">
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
            onStartDownload={() => undefined}
            isStartingDownload={false}
            onReset={handleReset}
          />
        )}
      </main>
    </div>
  );
}
