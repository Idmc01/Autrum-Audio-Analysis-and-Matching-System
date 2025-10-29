
import io
import os
import json
import zipfile
import soundfile as sf
import numpy as np

def unpack_atm(path: str) -> dict:
    """
    Carga un archivo .atm (ZIP) y devuelve un diccionario con:
      - audio: np.ndarray, señal de audio (float32, [-1,1])
      - sample_rate: int, Hz
      - spectrum_frames: np.ndarray (n_frames, n_bins), magnitudes en dB
      - freq_bins: np.ndarray (n_bins,), frecuencias en Hz
      - time_stamps: np.ndarray (n_frames,), tiempos en segundos
      - fft_params: dict, parámetros usados para la FFT
      - manifest: dict, resumen general del archivo
    """
    with zipfile.ZipFile(path, "r") as zf:
        # === audio.wav ===
        with zf.open("data/audio.wav") as f:
            audio, sr = sf.read(io.BytesIO(f.read()), dtype="float32")

        # === espectro ===
        with zf.open("data/spectrum_frames.npy") as f:
            spectrum_frames = np.load(f)

        # === bins de frecuencia ===
        with zf.open("data/freq_bins.npy") as f:
            freq_bins = np.load(f)

        # === timestamps ===
        with zf.open("data/time_stamps.npy") as f:
            time_stamps = np.load(f)

        # === parámetros de FFT ===
        with zf.open("data/fft_params.json") as f:
            fft_params = json.load(f)

        # === manifest general ===
        with zf.open("manifest.json") as f:
            manifest = json.load(f)

    return {
        "audio": audio,
        "sample_rate": sr,
        "spectrum_frames": spectrum_frames,
        "freq_bins": freq_bins,
        "time_stamps": time_stamps,
        "fft_params": fft_params,
        "manifest": manifest,
    }

