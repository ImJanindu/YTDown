import type {
  AnalyzeResponse,
  AnalyzeScope,
  DownloadProgressEvent,
  DownloadRequestPayload,
  SystemInfo,
} from '../types/media';

async function parseErrorMessage(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as { detail?: string };
    if (typeof data.detail === 'string' && data.detail.trim()) {
      return data.detail;
    }
  } catch {
    // Fallback to HTTP status text
  }
  return `Request failed (${response.status})`;
}

export async function fetchSystemInfo(): Promise<SystemInfo> {
  const response = await fetch('/api/system/info');
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  return (await response.json()) as SystemInfo;
}

export async function analyzeMediaUrl(
  url: string,
  scope: AnalyzeScope = 'auto',
): Promise<AnalyzeResponse> {
  const response = await fetch('/api/analyze', {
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
  const response = await fetch('/api/downloads', {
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
  const response = await fetch(`/api/downloads/${encodeURIComponent(jobId)}/cancel`, {
    method: 'POST',
  });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
}

export async function openDownloadFolder(jobId: string): Promise<void> {
  const response = await fetch(`/api/downloads/${encodeURIComponent(jobId)}/open-folder`, {
    method: 'POST',
  });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
}

export function getCompletedFileUrl(jobId: string): string {
  return `/api/downloads/${encodeURIComponent(jobId)}/file`;
}

