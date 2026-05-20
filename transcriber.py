"""Faster-Whisper wrapper with lazy, cached model loading."""
from threading import Lock
from typing import Optional

from faster_whisper import WhisperModel

_models: dict = {}
_lock = Lock()


def get_model(
    model_size: str = "small",
    device: str = "cpu",
    compute_type: str = "int8",
) -> WhisperModel:
    """Load and cache a WhisperModel instance.

    int8 on CPU keeps memory low (~1-2 GB for 'small'), with negligible
    accuracy loss vs fp16.
    """
    key = (model_size, device, compute_type)
    with _lock:
        if key not in _models:
            _models[key] = WhisperModel(
                model_size,
                device=device,
                compute_type=compute_type,
            )
        return _models[key]


def transcribe_audio(
    audio_path: str,
    model_size: str = "small",
    language: Optional[str] = None,
    task: str = "transcribe",
    beam_size: int = 5,
) -> dict:
    """Transcribe a single audio/video file.

    Args:
        audio_path: path to any audio/video file ffmpeg can read.
        model_size: tiny | base | small | medium.
        language: ISO code (e.g. "en", "hi") or None to auto-detect.
        task: "transcribe" or "translate" (translate -> English).

    Returns:
        dict with segments, language, language_probability, duration, full_text.
    """
    model = get_model(model_size)
    segments_iter, info = model.transcribe(
        audio_path,
        language=language,
        task=task,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 500},
        beam_size=beam_size,
    )

    segments = []
    for seg in segments_iter:
        segments.append(
            {
                "start": float(seg.start) if seg.start is not None else 0.0,
                "end": float(seg.end) if seg.end is not None else 0.0,
                "text": (seg.text or "").strip(),
            }
        )

    full_text = " ".join(s["text"] for s in segments).strip()

    return {
        "segments": segments,
        "language": info.language,
        "language_probability": float(info.language_probability or 0.0),
        "duration": float(info.duration or 0.0),
        "full_text": full_text,
    }
