"""URL analysis endpoint for auto-detecting media type and available formats."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.schemas.media import AnalyzeRequest, AnalyzeResponse
from app.services.analyzer import MediaAnalysisError, analyze_url
from app.services.url_detector import InvalidYouTubeURLError

router = APIRouter(prefix="/api", tags=["analyze"])


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze_media(payload: AnalyzeRequest) -> AnalyzeResponse:
    try:
        return await analyze_url(payload.url, scope=payload.scope)
    except InvalidYouTubeURLError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except MediaAnalysisError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

