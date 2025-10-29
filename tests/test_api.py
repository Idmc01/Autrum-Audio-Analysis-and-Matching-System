# tests/test_search.py
import requests, base64

API_URL = "http://127.0.0.1:8000/api/search"

# Usa un WAV de tests/samples
with open("tests/samples/tone_440.wav", "rb") as f:
    wav_b64 = base64.b64encode(f.read()).decode("utf-8")

resp = requests.post(API_URL, json={"audio_base64": wav_b64})
print("Status:", resp.status_code)
print("Respuesta:", resp.json())
