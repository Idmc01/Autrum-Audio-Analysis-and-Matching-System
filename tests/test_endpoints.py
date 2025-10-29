import base64
import requests
import soundfile as sf

API = "http://127.0.0.1:8000"

# === 1. Cargar un WAV de pruebas y convertirlo a Base64 ===
wav_path = "tests/samples/chirp_200_2000.wav"   # puedes cambiarlo por otro
data, sr = sf.read(wav_path, dtype="float32")
with open(wav_path, "rb") as f:
    audio_b64 = base64.b64encode(f.read()).decode("utf-8")

# === 2. Probar /api/store ===
store_payload = {
    "name": "test_audio",
    "description": "Audio de prueba",
    "audio_base64": audio_b64
}
r = requests.post(f"{API}/api/store", json=store_payload)
print("STORE status:", r.status_code)
try:
    print("STORE response:", r.json())
except Exception:
    print("STORE raw response:", r.text)

# === 3. Probar /api/search ===
search_payload = {"audio_base64": audio_b64}
r = requests.post(f"{API}/api/search", json=search_payload)
print("SEARCH status:", r.status_code)
try:
    print("SEARCH response:", r.json())
except Exception:
    print("SEARCH raw response:", r.text)
