"""Helpers for validation, formatting, and filenames."""
import os
import re
import shutil
import subprocess
from datetime import datetime

# Limits agreed in spec: 500 MB / 2 hours
MAX_FILE_SIZE_MB = 500
MAX_DURATION_SECONDS = 2 * 60 * 60  # 7200s


def format_timestamp(seconds: float, srt: bool = False) -> str:
    """Format seconds as HH:MM:SS.mmm (or HH:MM:SS,mmm for SRT)."""
    if seconds is None or seconds < 0:
        seconds = 0.0
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds - hours * 3600 - minutes * 60
    whole = int(secs)
    millis = int(round((secs - whole) * 1000))
    if millis == 1000:  # rounding edge case
        whole += 1
        millis = 0
    sep = "," if srt else "."
    return f"{hours:02d}:{minutes:02d}:{whole:02d}{sep}{millis:03d}"


def get_audio_duration(path: str):
    """Return duration in seconds via ffprobe, or None if unavailable."""
    if not shutil.which("ffprobe"):
        return None
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                path,
            ],
            capture_output=True, text=True, timeout=30,
        )
        out = result.stdout.strip()
        return float(out) if out else None
    except Exception:
        return None


def validate_file(path: str):
    """Return (ok, message)."""
    if not path or not os.path.exists(path):
        return False, "File not found."
    size_mb = os.path.getsize(path) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        return False, (
            f"File is {size_mb:.1f} MB. Max allowed is {MAX_FILE_SIZE_MB} MB."
        )
    duration = get_audio_duration(path)
    if duration is not None and duration > MAX_DURATION_SECONDS:
        return False, (
            f"Audio is {duration / 60:.1f} min. Max allowed is "
            f"{MAX_DURATION_SECONDS / 60:.0f} min."
        )
    return True, "OK"


def safe_filename(name: str) -> str:
    """Sanitize a string to be safe for use as a filename."""
    if not name:
        name = "transcript"
    name = re.sub(r"[^\w\-.]", "_", name)
    return name[:80]


def session_stamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None
