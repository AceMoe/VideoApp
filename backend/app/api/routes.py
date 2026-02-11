from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.models import (
    ClipCandidate,
    ParseRequest,
    ParseResponse,
    RenderRequest,
    RenderResponse,
    SearchMatchRequest,
    SearchMatchResponse,
    SentenceMatch,
)
from app.services.alignment_service import AlignmentService
from app.services.cache_manager import CacheManager
from app.services.matching_service import MatchingService
from app.services.pexels_service import PexelsService
from app.services.pixabay_service import PixabayService
from app.services.render_service import RenderService
from app.utils.sentence_parser import split_sentences

router = APIRouter(prefix="/api", tags=["videoapp"])
cache = CacheManager()
pixabay_service = PixabayService(cache)
pexels_service = PexelsService(cache)
matching_service = MatchingService()
alignment_service = AlignmentService()
render_service = RenderService(cache)


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/parse", response_model=ParseResponse)
def parse_script(payload: ParseRequest) -> ParseResponse:
    return ParseResponse(sentences=split_sentences(payload.script_text))


@router.post("/search-match", response_model=SearchMatchResponse)
async def search_match(payload: SearchMatchRequest) -> SearchMatchResponse:
    sentences = split_sentences(payload.script_text)
    results: list[SentenceMatch] = []

    for sentence in sentences:
        candidates: list[dict] = []
        for query in matching_service.build_queries(sentence):
            pixabay_results = await pixabay_service.search_videos(query)
            pexels_results = await pexels_service.search_videos(query)
            candidates = pixabay_results + pexels_results
            if candidates:
                break

        best, alternatives = matching_service.select_best_clip(sentence, candidates, payload.min_duration_sec)
        results.append(
            SentenceMatch(
                sentence=sentence,
                selected_clip=ClipCandidate(**best) if best else None,
                alternatives=[ClipCandidate(**clip) for clip in alternatives],
            )
        )

    return SearchMatchResponse(sentences=sentences, matches=results)


@router.post("/render", response_model=RenderResponse)
def render_video(payload: RenderRequest) -> RenderResponse:
    try:
        sentences = [item.sentence for item in payload.sentence_matches]
        durations = alignment_service.estimate_durations(
            sentences,
            transcript_text=payload.transcript_text,
            narration_audio_path=payload.narration_audio_path,
        )
        video_path, project_path = render_service.render(
            sentence_matches=payload.sentence_matches,
            durations=durations,
            output_folder=payload.output_folder,
            output_filename=payload.output_filename,
            narration_audio_path=payload.narration_audio_path,
        )
        return RenderResponse(output_video_path=video_path, project_json_path=project_path)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc)) from exc
