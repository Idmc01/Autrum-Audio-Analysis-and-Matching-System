from fastapi import FastAPI, Depends
import base64, io, uuid
import soundfile as sf
import numpy as np
from sqlalchemy.orm import Session
from atm import pack_atm

# --- Importar módulos internos ---
from server.models import AudioEntry, SessionLocal
from server.storage import save_audio_and_fft
from analyzer.dsp import compute_spectrum_frames
from analyzer.types import AudioData
from server.comparator import compare_with_database
from server.schemas import (
    StoreRequest,
    StoreResponse,
    SearchRequest,
    SearchResponse
)

app = FastAPI(title="Autrum Server", version="1.0")

# -----------------------------
# Dependencia DB
# -----------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# -----------------------------
# Endpoint /api/store
# -----------------------------
@app.post("/api/store", response_model=StoreResponse)
def api_store(req: StoreRequest, db: Session = Depends(get_db)):
    # 1. ID único
    file_id = str(uuid.uuid4())

    # 2. Decodificar audio Base64 → WAV en memoria
    wav_bytes = base64.b64decode(req.audio_base64)
    data, sr = sf.read(io.BytesIO(wav_bytes), dtype="float32", always_2d=True)

    # Convertir a mono
    mono = data.mean(axis=1).astype(np.float32)
    audio = AudioData(samples=mono, sample_rate=sr)

    # 3. Calcular espectrograma
    nfft = 2048
    hop = 512
    spectrum, freq_bins, time_stamps = compute_spectrum_frames(audio, nfft=nfft, hop=hop)

    # 4. Guardar WAV + Zarr
    wav_path, zarr_path = save_audio_and_fft(
        req.audio_base64, file_id, spectrum, freq_bins, time_stamps, sr
    )

    # Crear también un .atm junto al Zarr
    atm_path = zarr_path.replace(".zarr", ".atm")
    pack_atm(
        output_atm_path=atm_path,
        audio=audio,
        spectrum_frames=spectrum,
        freq_bins=freq_bins,
        time_stamps=time_stamps,
        nfft=nfft,
        hop=hop,
        window="hann",
        mode="batch",
    )

    # 5. Insertar en DB
    duration = len(mono) / sr
    entry = AudioEntry(
        name=req.name,
        description=req.description,
        sample_rate=sr,
        duration_seconds=duration,
        wav_path=wav_path,
        zarr_path=zarr_path,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)

    # 6. Respuesta
    return {
        "id": entry.id,
        "name": entry.name,
        "description": entry.description,
        "sample_rate": sr,
        "duration_seconds": duration,
    }

# -----------------------------
# Endpoint /api/search
# -----------------------------
@app.post("/api/search", response_model=SearchResponse)
def api_search(req: SearchRequest, db: Session = Depends(get_db)):
    results = compare_with_database(req.audio_base64, db, top_k=5)
    return {"results": results}
