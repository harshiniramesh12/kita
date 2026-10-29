"""Audio helpers: normalise MIME types and convert to WAV with PyAV (bundled FFmpeg)."""

import io
import wave

import av
import numpy as np

from src.config import settings


def base_mime(content_type: str) -> str:
    return content_type.split(";", 1)[0].strip().lower()


def decode_pcm(audio: bytes, sample_rate: int) -> np.ndarray:
    """Decode any container/codec PyAV understands into mono int16 samples."""
    resampler = av.AudioResampler(format="s16", layout="mono", rate=sample_rate)
    chunks: list[np.ndarray] = []
    with av.open(io.BytesIO(audio)) as container:
        for frame in container.decode(audio=0):
            for resampled in resampler.resample(frame):
                chunks.append(resampled.to_ndarray().reshape(-1))
        for resampled in resampler.resample(None):
            chunks.append(resampled.to_ndarray().reshape(-1))
    return np.concatenate(chunks).astype(np.int16) if chunks else np.zeros(0, dtype=np.int16)


def to_wav(audio: bytes) -> bytes:
    """Convert audio to mono 16-bit PCM WAV."""
    pcm = decode_pcm(audio, settings.WAV_SAMPLE_RATE)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(settings.WAV_SAMPLE_RATE)
        wav.writeframes(pcm.tobytes())
    return buffer.getvalue()


def ensure_format(audio: bytes, content_type: str, accepted: set[str]) -> tuple[bytes, str]:
    """Return audio unchanged if its MIME type is accepted, otherwise convert to WAV."""
    mime = base_mime(content_type)
    if mime in accepted:
        return audio, mime
    return to_wav(audio), "audio/wav"
