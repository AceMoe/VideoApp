from __future__ import annotations

from pydantic import BaseModel, Field


class ParseRequest(BaseModel):
    script_text: str


class ParseResponse(BaseModel):
    sentences: list[str]


class ClipCandidate(BaseModel):
    source: str
    clip_id: str
    url: str
    preview_url: str | None = None
    duration: float = 0.0
    width: int = 0
    height: int = 0
    title: str = ""
    description: str = ""
    score: float = 0.0


class SentenceMatch(BaseModel):
    sentence: str
    selected_clip: ClipCandidate | None = None
    alternatives: list[ClipCandidate] = Field(default_factory=list)


class SearchMatchRequest(BaseModel):
    script_text: str
    min_duration_sec: float = 3.0


class SearchMatchResponse(BaseModel):
    sentences: list[str]
    matches: list[SentenceMatch]


class RenderRequest(BaseModel):
    output_folder: str
    output_filename: str = "final_video.mp4"
    sentence_matches: list[SentenceMatch]
    narration_audio_path: str | None = None
    transcript_text: str | None = None


class RenderResponse(BaseModel):
    output_video_path: str
    project_json_path: str
