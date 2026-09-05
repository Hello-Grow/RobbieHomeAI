"""One-time download of the open Kokoro ONNX model files for Home AI."""
from pathlib import Path
from urllib.request import urlretrieve

MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/kokoro-v1.0.onnx"
VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/voices-v1.0.bin"

target = Path(__file__).resolve().parents[1] / "backend" / "models" / "kokoro"
target.mkdir(parents=True, exist_ok=True)
for url, name in ((MODEL_URL, "kokoro-v1.0.onnx"), (VOICES_URL, "voices-v1.0.bin")):
    destination = target / name
    if destination.exists():
        print(f"Already present: {destination.name}")
    else:
        print(f"Downloading {destination.name}...")
        urlretrieve(url, destination)
print("Kokoro model files are ready.")
