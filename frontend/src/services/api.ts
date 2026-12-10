import type {
  AnalyzeResponse,
  AnalyzeScope,
  AppSettings,
  DownloadProgressEvent,
  DownloadRequestPayload,
  SettingsUpdatePayload,
  SystemInfo,
} from '../types/media';

// eslint-disable-next-line no-control-regex
const ANSI_ESCAPE_RE = /\x1b\[[0-9;]*m/g;

export function sanitizeUiError(raw: string, fallback = 'Something went wrong. Please try again.'): string {
  const cleaned = raw
    .replace(ANSI_ESCAPE_RE, '')
    .replace(/<[^>]*>/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();

  if (!cleaned) {
    return fallback;
  }

  if (
    cleaned === 'Failed to fetch' ||
    cleaned.includes('NetworkError') ||
    cleaned.includes('Load failed')
  ) {
    return 'Cannot connect to the YTDown backend. Make sure the local server is running.';
  }

  if (cleaned.length > 160) {
    return `${cleaned.slice(0, 157).trimEnd()}...`;
  }

  return cleaned;
}

async function safeFetch(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  try {
    return await fetch(input, init);
  } catch {
    throw new Error('Cannot connect to the YTDown backend. Make sure the local server is running.');
  }
}

async function parseErrorMessage(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as { detail?: unknown };
    if (typeof data.detail === 'string' && data.detail.trim()) {
      return sanitizeUiError(data.detail);
    }
  } catch {
    // Non-JSON error body (e.g. proxy 502 when backend is restarting)
  }

  if (response.status >= 500) {
    return 'Local download service is unavailable or encountered an error. Check terminal logs.';
  }
  return `Request could not be completed (HTTP ${response.status}).`;
}

export async function fetchSystemInfo(): Promise<SystemInfo> {
  const response = await safeFetch('/api/system/info');
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  return (await response.json()) as SystemInfo;
}

export async function analyzeMediaUrl(
  url: string,
  scope: AnalyzeScope = 'auto',
): Promise<AnalyzeResponse> {
  const response = await safeFetch('/api/analyze', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url, scope }),
  });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  return (await response.json()) as AnalyzeResponse;
}

export async function startDownloadJob(
  payload: DownloadRequestPayload,
): Promise<{ job_id: string }> {
  const response = await safeFetch('/api/downloads', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  return (await response.json()) as { job_id: string };
}

export function subscribeDownloadEvents(
  jobId: string,
  onEvent: (event: DownloadProgressEvent) => void,
  onConnectionError?: () => void,
): () => void {
  const source = new EventSource(`/api/downloads/${encodeURIComponent(jobId)}/events`);
  let isTerminal = false;

  source.onmessage = (message) => {
    try {
      const event = JSON.parse(message.data) as DownloadProgressEvent;
      if (event.error_message) {
        event.error_message = sanitizeUiError(event.error_message);
      }
      if (
        event.status === 'completed' ||
        event.status === 'cancelled' ||
        event.status === 'error'
      ) {
        isTerminal = true;
      }
      onEvent(event);
      if (isTerminal) {
        source.close();
      }
    } catch {
      // Ignore non-JSON keepalive frames
    }
  };

  source.onerror = () => {
    if (!isTerminal) {
      source.close();
      onConnectionError?.();
    }
  };

  return () => {
    source.close();
  };
}

export async function cancelDownloadJob(jobId: string): Promise<void> {
  const response = await safeFetch(`/api/downloads/${encodeURIComponent(jobId)}/cancel`, {
    method: 'POST',
  });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
}

export async function openDownloadFolder(jobId: string): Promise<void> {
  const response = await safeFetch(`/api/downloads/${encodeURIComponent(jobId)}/open-folder`, {
    method: 'POST',
  });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
}

export function getCompletedFileUrl(jobId: string): string {
  return `/api/downloads/${encodeURIComponent(jobId)}/file`;
}

export async function fetchSettings(): Promise<AppSettings> {
  const response = await safeFetch('/api/settings');
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  return (await response.json()) as AppSettings;
}

export async function updateSettings(payload: SettingsUpdatePayload): Promise<AppSettings> {
  const response = await safeFetch('/api/settings', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  return (await response.json()) as AppSettings;
}

export async function browseDownloadFolder(): Promise<string | null> {
  const response = await safeFetch('/api/settings/browse-folder', {
    method: 'POST',
  });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  const data = (await response.json()) as { path: string | null };
  return data.path;
}

export async function browseCookiesFile(): Promise<string | null> {
  const response = await safeFetch('/api/settings/browse-cookies', {
    method: 'POST',
  });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  const data = (await response.json()) as { path: string | null };
  return data.path;
}

export async function openExternalUrl(url: string): Promise<void> {
  const response = await safeFetch('/api/system/open-external', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
  });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
}
