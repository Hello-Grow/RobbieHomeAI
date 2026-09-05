"""Optional on-device Kokoro ONNX speech synthesis."""
from io import BytesIO
from pathlib import Path
from threading import Lock
from ...config import get_settings

_engine = None
_engine_lock = Lock()
_synthesis_lock = Lock()


class KokoroTTS:
    voices = ["af_heart", "af_bella", "af_sarah", "am_michael", "bf_emma", "bm_george"]

    def __init__(self):
        self.model_dir: Path = get_settings().tts_model_dir
        self.model = self.model_dir / "kokoro-v1.0.onnx"
        self.voices_file = self.model_dir / "voices-v1.0.bin"

    def available(self) -> bool:
        return self.model.is_file() and self.voices_file.is_file()

    def _get_engine(self):
        global _engine
        with _engine_lock:
            if _engine is None:
                from kokoro_onnx import Kokoro
                _engine = Kokoro(str(self.model), str(self.voices_file))
            return _engine

    def synthesize(self, text: str, voice: str, speed: float = 1.0) -> bytes:
        if not self.available():
            raise RuntimeError("Kokoro model files are not installed")
        if voice not in self.voices:
            raise ValueError("Unsupported voice")
        import soundfile as sf
        # The ONNX session is CPU-heavy and should only synthesize one reply at a time.
        # This prevents overlapping requests from competing for the Surface's CPU.
        with _synthesis_lock:
            samples, sample_rate = self._get_engine().create(text, voice=voice, speed=speed, lang="en-us")
        output = BytesIO(); sf.write(output, samples, sample_rate, format="WAV")
        return output.getvalue()
