# server/storage.py
import os
import base64
import zarr
import numpy as np

RAW_DIR = "data/raw"
ZARR_DIR = "data/zarr"

# Crear carpetas si no existen
os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(ZARR_DIR, exist_ok=True)

def save_audio_and_fft(audio_base64: str, file_id: str,
                       spectrum_frames: np.ndarray,
                       freq_bins: np.ndarray,
                       time_stamps: np.ndarray,
                       sr: int):
    """
    Guarda un audio crudo en WAV y su FFT en formato Zarr.
    Retorna (wav_path, zarr_path).
    """

    # --- Guardar WAV crudo ---
    wav_bytes = base64.b64decode(audio_base64)
    wav_path = os.path.join(RAW_DIR, f"{file_id}.wav")
    with open(wav_path, "wb") as f:
        f.write(wav_bytes)

    # --- Guardar espectrograma en Zarr ---
    zarr_path = os.path.join(ZARR_DIR, f"{file_id}.zarr")
    store = zarr.DirectoryStore(zarr_path)
    root = zarr.group(store=store, overwrite=True)

    root.create_dataset("spectrum_frames", data=spectrum_frames, dtype="float32")
    root.create_dataset("freq_bins", data=freq_bins, dtype="float32")
    root.create_dataset("time_stamps", data=time_stamps, dtype="float32")
    root.attrs["sample_rate"] = sr

    return wav_path, zarr_path
