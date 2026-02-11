from __future__ import annotations

import json
import subprocess
from pathlib import Path

import httpx

from app.models import SentenceMatch
from app.services.cache_manager import CacheManager


class RenderService:
    def __init__(self, cache: CacheManager) -> None:
        self.cache = cache

    def download_with_retry(self, url: str, retries: int = 3) -> Path:
        destination = self.cache.get_download_path(url)
        if destination.exists():
            return destination

        last_error: Exception | None = None
        for _ in range(retries):
            try:
                with httpx.Client(timeout=60) as client:
                    response = client.get(url)
                    response.raise_for_status()
                destination.write_bytes(response.content)
                return destination
            except Exception as exc:  # noqa: BLE001
                last_error = exc
        raise RuntimeError(f"Failed downloading clip after retries: {url}") from last_error

    def _run_ffmpeg(self, cmd: list[str]) -> None:
        process = subprocess.run(cmd, capture_output=True, text=True)
        if process.returncode != 0:
            raise RuntimeError(f"FFmpeg failed: {process.stderr}")

    def render(
        self,
        sentence_matches: list[SentenceMatch],
        durations: list[float],
        output_folder: str,
        output_filename: str,
        narration_audio_path: str | None = None,
    ) -> tuple[str, str]:
        out_dir = Path(output_folder)
        out_dir.mkdir(parents=True, exist_ok=True)
        work_dir = out_dir / "_intermediate"
        work_dir.mkdir(parents=True, exist_ok=True)

        normalized_files: list[Path] = []
        for idx, match in enumerate(sentence_matches):
            clip = match.selected_clip
            if not clip:
                continue
            source_path = self.download_with_retry(clip.url)
            normalized = work_dir / f"segment_{idx:03d}.mp4"
            duration = durations[idx] if idx < len(durations) else 4.0
            cmd = [
                "ffmpeg",
                "-y",
                "-stream_loop",
                "-1",
                "-i",
                str(source_path),
                "-t",
                f"{duration:.2f}",
                "-vf",
                "scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=30",
                "-an",
                str(normalized),
            ]
            self._run_ffmpeg(cmd)
            normalized_files.append(normalized)

        if not normalized_files:
            raise ValueError("No clips selected for rendering.")

        final_output = out_dir / output_filename
        if len(normalized_files) == 1:
            base_cmd = ["ffmpeg", "-y", "-i", str(normalized_files[0])]
            if narration_audio_path:
                base_cmd += ["-i", narration_audio_path, "-c:v", "libx264", "-c:a", "aac", "-shortest", str(final_output)]
            else:
                base_cmd += ["-c:v", "libx264", str(final_output)]
            self._run_ffmpeg(base_cmd)
        else:
            inputs = []
            for file in normalized_files:
                inputs.extend(["-i", str(file)])

            transition = 0.3
            filter_parts = []
            offset = durations[0] - transition
            filter_parts.append(f"[0:v][1:v]xfade=transition=fade:duration={transition}:offset={offset}[v1]")
            for i in range(2, len(normalized_files)):
                offset += durations[i - 1] - transition
                filter_parts.append(f"[v{i-1}][{i}:v]xfade=transition=fade:duration={transition}:offset={offset}[v{i}]")
            output_stream = f"[v{len(normalized_files)-1}]"

            cmd = ["ffmpeg", "-y", *inputs, "-filter_complex", ";".join(filter_parts), "-map", output_stream]
            if narration_audio_path:
                cmd.extend(["-i", narration_audio_path, "-map", f"{len(normalized_files)}:a", "-c:a", "aac", "-shortest"])
            cmd.extend(["-c:v", "libx264", str(final_output)])
            self._run_ffmpeg(cmd)

        project_json = out_dir / "project.json"
        payload = {
            "sentences": [item.sentence for item in sentence_matches],
            "clips": [item.selected_clip.model_dump() if item.selected_clip else None for item in sentence_matches],
            "timings": durations,
            "local_paths": [str(path) for path in normalized_files],
            "output_video": str(final_output),
        }
        project_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")

        return str(final_output), str(project_json)
