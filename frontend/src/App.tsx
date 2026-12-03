import { useState } from 'react';
import { AmbientBackground } from './components/AmbientBackground';
import { Navbar } from './components/Navbar';
import { UrlInputCard } from './components/UrlInputCard';
import { analyzeMediaUrl } from './services/api';
import type { AnalyzeResponse } from './types/media';

export default function App() {
  const [url, setUrl] = useState('');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);

  const handleAnalyze = async () => {
    setError(null);
    setIsAnalyzing(true);
    try {
      const result = await analyzeMediaUrl(url.trim(), 'auto');
      setAnalysis(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to analyze this link.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleReset = () => {
    setUrl('');
    setAnalysis(null);
    setError(null);
  };

  return (
    <div className="relative flex min-h-screen flex-col">
      <AmbientBackground />
      <Navbar
        onOpenInfo={() => undefined}
        onOpenAbout={() => undefined}
        onResetHome={handleReset}
      />
      <main className="mx-auto flex w-full max-w-4xl flex-1 flex-col items-center justify-center px-4 py-12 sm:px-6">
        <UrlInputCard
          url={url}
          onUrlChange={(value) => {
            setUrl(value);
            if (error) setError(null);
          }}
          onSubmit={handleAnalyze}
          isAnalyzing={isAnalyzing}
          error={error}
          compact={Boolean(analysis)}
        />
      </main>
    </div>
  );
}
