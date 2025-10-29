# Empaquetamos todo lo que va a estar en el archivo .atm

from __future__ import annotations

import io
import os
import json
import zipfile
from datetime import datetime
from typing import Literal

import numpy as np
import soundfile as sf

from analyzer.types import AudioData
from analyzer.config import (
    validate_sample_rate,
    validate_hop,
    validate_nfft
)

# Rutas internas del .atm
_AUDIO_WAV_PATH = "data/audio.wav"
_FFT_PARAMS_PATH = "data/fft_params.json"
_SPECTRUM_PATH   = "data/spectrum_frames.npy"
_FREQ_BINS_PATH  = "data/freq_bins.npy"
_TIME_STAMPS_PATH= "data/time_stamps.npy"
_MANIFEST_PATH   = "manifest.json"

#Convierte en float32 si hace falta
def _ensure_float32(x: np.ndarray) -> np.ndarray:
    if x.dtype != np.float32:
        return x.astype(np.float32, copy=False)
    return x

def _write_wav_to_bytes(audio: AudioData, subtype: Literal["PCM_16", "FLOAT"] = "PCM_16") -> bytes:
    """
    Serializa el audio mono a un WAV en memoria y devuelve los bytes.
    """
    if audio.samples.ndim != 1:
        raise ValueError("audio.samples debe ser un vector 1D (mono).")
    validate_sample_rate(audio.sample_rate)

    buf = io.BytesIO()

    #Tenemos que especificar el formato .WAV
    sf.write(
        file=buf,
        data=_ensure_float32(audio.samples),
        samplerate=int(audio.sample_rate),
        subtype=subtype,
        format="WAV"
    )
    return buf.getvalue()

def _npy_bytes(arr: np.ndarray) -> bytes:
    """
    Serializa un np.ndarray a formato .npy en memoria
    """
    buf = io.BytesIO()
    np.save(buf, arr, allow_pickle=False)
    return buf.getvalue()

def _json_bytes(obj: dict) -> bytes:
    """Serializa un dict a JSON UTF-8"""
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), indent=2).encode("utf-8")

def _iso_now() -> str:
    """Fecha/hora"""
    return datetime.now().astimezone().isoformat()

def _validate_shapes_and_types(
    audio: AudioData,
    spectrum_frames: np.ndarray,
    freq_bins: np.ndarray,
    time_stamps: np.ndarray,
    nfft: int,
    hop: int,
    window: str,
    mode: str,
):
    if not isinstance(audio, AudioData):
        raise TypeError("audio debe ser un AudioData válido.")
    if audio.samples.ndim != 1:
        raise ValueError("audio.samples debe ser 1D (mono).")
    validate_sample_rate(audio.sample_rate)

    # Parámetros DSP
    validate_nfft(nfft)
    validate_hop(hop, nfft)
    if window.lower() != "hann":
        raise ValueError("Sólo se admite window='hann' en esta versión mínima.")
    if mode not in ("batch", "stream"):
        raise ValueError("mode debe ser 'batch' o 'stream'.")

    # Arrays espectrales
    if spectrum_frames.ndim != 2:
        raise ValueError("spectrum_frames debe ser 2D (n_frames, n_bins).")
    if freq_bins.ndim != 1:
        raise ValueError("freq_bins debe ser 1D (n_bins,).")
    if time_stamps.ndim != 1:
        raise ValueError("time_stamps debe ser 1D (n_frames,).")

    n_frames, n_bins = spectrum_frames.shape
    if freq_bins.shape[0] != n_bins:
        raise ValueError(
            f"Inconsistencia: freq_bins tiene {freq_bins.shape[0]} elementos "
            f"pero spectrum_frames tiene {n_bins} columnas."
        )
    if time_stamps.shape[0] != n_frames:
        raise ValueError(
            f"Inconsistencia: time_stamps tiene {time_stamps.shape[0]} elementos "
            f"pero spectrum_frames tiene {n_frames} filas."
        )

def pack_atm(
    output_atm_path: str,
    audio: AudioData,
    spectrum_frames: np.ndarray,
    freq_bins: np.ndarray,
    time_stamps: np.ndarray,
    nfft: int,
    hop: int,
    window: str,
    mode: Literal["batch", "stream"],
    wav_subtype: Literal["PCM_16","FLOAT"] = "PCM_16",
):
    """
    Empaqueta todo en un único archivo .atm (ZIP) con:
      - data/audio.wav
      - data/fft_params.json
      - data/spectrum_frames.npy
      - data/freq_bins.npy
      - data/time_stamps.npy
      - manifest.json

    Requisitos de entrada:
      - audio: AudioData mono (samples float32 en [-1,1], sample_rate int>0)
      - spectrum_frames: (n_frames, n_bins) float32 dB
      - freq_bins: (n_bins,) float32 Hz
      - time_stamps: (n_frames,) float32 s
      - nfft: int par > 0
      - hop:  int 0 < hop <= nfft
      - window: 'hann'
      - mode: 'batch' | 'stream'

    Si el archivo destino existe, se reemplaza atómicamente.
    """
    if not output_atm_path or not isinstance(output_atm_path, str):
        raise ValueError("Ruta de salida .atm inválida (se esperaba un string no vacío).")

    # Validar coherencia de entradas
    _validate_shapes_and_types(
        audio=audio,
        spectrum_frames=spectrum_frames,
        freq_bins=freq_bins,
        time_stamps=time_stamps,
        nfft=nfft,
        hop=hop,
        window=window,
        mode=mode,
    )

    # Normalizar dtypes a float32 (si hiciera falta)
    S = _ensure_float32(spectrum_frames)
    F = _ensure_float32(freq_bins)
    T = _ensure_float32(time_stamps)

    # Metadatos
    created_at = _iso_now()
    n_frames, n_bins = S.shape
    duration_seconds = float(audio.samples.shape[0]) / float(audio.sample_rate)

    fft_params = {
        "version": "ATMv1",
        "sample_rate": int(audio.sample_rate),
        "nfft": int(nfft),
        "hop": int(hop),
        "window": str(window).lower(),
        "channels": 1,
        "mode": str(mode),
        "created_at": created_at,
    }

    manifest = {
        "version": "ATMv1",
        "created_at": created_at,
        "duration_seconds": duration_seconds,
        "n_samples": int(audio.samples.shape[0]),
        "n_frames": int(n_frames),
        "n_bins": int(n_bins),
        "sample_rate": int(audio.sample_rate),
        "files": [
            _AUDIO_WAV_PATH,
            _FFT_PARAMS_PATH,
            _SPECTRUM_PATH,
            _FREQ_BINS_PATH,
            _TIME_STAMPS_PATH,
            _MANIFEST_PATH,
        ],
    }

    # Asegurar carpeta de salida
    out_dir = os.path.dirname(os.path.abspath(output_atm_path))
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)

    # Escribir a un ZIP temporal y luego mover a destino para atomicidad
    tmp_path = output_atm_path + ".tmp"

    # Serializar contenidos a bytes (memoria)
    audio_bytes = _write_wav_to_bytes(audio, subtype=wav_subtype)
    fft_params_bytes = _json_bytes(fft_params)
    manifest_bytes = _json_bytes(manifest)
    spectrum_bytes = _npy_bytes(S)
    freq_bins_bytes = _npy_bytes(F)
    time_stamps_bytes = _npy_bytes(T)

    try:
        with zipfile.ZipFile(tmp_path, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(_AUDIO_WAV_PATH, audio_bytes)
            zf.writestr(_FFT_PARAMS_PATH, fft_params_bytes)
            zf.writestr(_SPECTRUM_PATH, spectrum_bytes)
            zf.writestr(_FREQ_BINS_PATH, freq_bins_bytes)
            zf.writestr(_TIME_STAMPS_PATH, time_stamps_bytes)
            zf.writestr(_MANIFEST_PATH, manifest_bytes)
        # Reemplazo atómico
        os.replace(tmp_path, output_atm_path)
    finally:
        # Limpieza por si quedó un .tmp (error a medio camino)
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass