"""Download orchestration, SSE progress streaming, cancel, file fetch, and folder reveal routes."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, StreamingResponse

from app.config import DEFAULT_DOWNLOAD_DIR
from app.schemas.media import DownloadProgressEvent, DownloadRequest, DownloadStartResponse
from app.services.downloader import download_manager
from app.services.url_detector import InvalidYouTubeURLError

router = APIRouter(prefix="/api/downloads", tags=["downloads"])


@router.post("", response_model=DownloadStartResponse)
async def create_download(payload: DownloadRequest) -> DownloadStartResponse:
    try:
        job_id = download_manager.start_download(payload)
        return DownloadStartResponse(job_id=job_id)
    except InvalidYouTubeURLError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{job_id}", response_model=DownloadProgressEvent)
async def get_download_status(job_id: str) -> DownloadProgressEvent:
    job = download_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Download job not found.")
    return job.latest_event


@router.get("/{job_id}/events")
async def stream_download_events(job_id: str) -> StreamingResponse:
    job = download_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Download job not found.")

    async def event_generator() -> AsyncGenerator[str, None]:
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[DownloadProgressEvent | None] = asyncio.Queue()
        subscriber = (loop, queue)
        job.subscribers.append(subscriber)
        try:
            yield f"data: {job.latest_event.model_dump_json()}\n\n"
            if job.done:
                return

            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15.0)
                except asyncio.TimeoutError:
                    if job.done:
                        yield f"data: {job.latest_event.model_dump_json()}\n\n"
                        break
                    yield ": keepalive\n\n"
                    continue

                if event is None:
                    break
                yield f"data: {event.model_dump_json()}\n\n"
        finally:
            if subscriber in job.subscribers:
                job.subscribers.remove(subscriber)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/{job_id}/cancel")
async def cancel_download(job_id: str) -> dict[str, bool]:
    if not download_manager.cancel_job(job_id):
        raise HTTPException(status_code=404, detail="Download job not found.")
    return {"cancelled": True}


@router.get("/{job_id}/file")
async def download_completed_file(job_id: str) -> FileResponse:
    job = download_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Download job not found.")
    if job.latest_event.status != "completed" or not job.latest_event.output_path:
        raise HTTPException(status_code=400, detail="Download is not ready for file transfer.")

    file_path = Path(job.latest_event.output_path).resolve()
    base_resolved = DEFAULT_DOWNLOAD_DIR.resolve()
    if not file_path.is_file() or not (
        file_path == base_resolved or base_resolved in file_path.parents
    ):
        raise HTTPException(status_code=404, detail="Downloaded file not found on disk.")

    return FileResponse(
        path=str(file_path),
        filename=file_path.name,
        media_type="application/octet-stream",
    )


@router.post("/{job_id}/open-folder")
async def open_download_folder(job_id: str) -> dict[str, str]:
    try:
        opened_path = download_manager.open_job_folder(job_id)
        return {"opened": opened_path}
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

