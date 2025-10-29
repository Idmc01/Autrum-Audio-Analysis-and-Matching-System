from typing import Tuple
import numpy as np
from scipy.fft import rfft, rfft, rfftfreq

from .types import AudioData
from .config import (
    DEFAULT_SAMPLE_RATA,
    validate_sample_rate,
    validate_nfft,
    validate_hop
)

_EPS = 1e-12 #Evitamos log(0)

def _hann_window(nfft: int) -> np.ndarray:
    """
    Ventana hann longitud nfft
    """

    #Usamos numpy para no agregar dependencias extra
    n = np.arange(nfft, dtype=np.float32)
    win = 0.5 - 0.5 * np.cos(2.0 * np.pi / (nfft - 1))
    return win.astype(np.float32, copy=False)

def _frame_signal(samples: np.ndarray, nfft: int, hop: int) -> np.ndarray:
    """
    Cortamos el vector 1D 'samples'
    avanzando 'hop' por cada cuadro
    """
    total = samples.shape[0]
    if total < nfft:
        raise ValueError(
            f"Audio demasiado corto para nfft={nfft}. n_samples={total} < nfft"
        )
    
    n_frames = 1 + (total - nfft) // hop
    frames = np.empty((n_frames, nfft), dtype=np.float32)

    start = 0

    for i in range(n_frames):
        frames[i, :] = samples[start : start + nfft]
        start += hop
    
    return frames #(n_frames, nfft)

def compute_spectrum_frames(audio: AudioData, nfft: int, hop: int, window: str = "hann") -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    
    #validaciones
    validate_sample_rate(audio.sample_rate)
    validate_nfft(nfft)
    validate_hop(hop, nfft)

    if audio.samples.ndim != 1:
        raise ValueError("Se esperaba audio mono 1D")
    
    #Ventaneo
    frames = _frame_signal(audio.samples, nfft, hop)

    #Ventana Hann
    if window.lower() != "hann":
        raise NotImplementedError("SOlo se admite Hann como ventana")
    win = _hann_window(nfft)

    # Ventana y FFT real
    n_frames = frames.shape[0]
    n_bins = (nfft // 2) + 1
    spectrum_frames = np.empty((n_frames, n_bins), dtype=np.float32)

    freq_bins = rfftfreq(nfft, d=1.0 / float(audio.sample_rate)).astype(np.float32)

    # Loop de FFT por frame
    # Normalizamos la magnitud por nnft para atenuar la dependencia del tamano ventana
    for i in range(n_frames):
        frame_win = frames[i, :] * win
        x = rfft(frame_win, n=nfft)
        mag = np.abs(x) / float(nfft)
        mag_db = 20.0 * np.log10(mag + _EPS)
        spectrum_frames[i, :] = mag_db.astype(np.float32, copy=False)

    # timestamps
    idx_centers = (np.arange(n_frames, dtype=np.float64) * hop) + (nfft / 2.0)
    time_stamps = (idx_centers / float(audio.sample_rate)).astype(np.float32)

    return spectrum_frames, freq_bins, time_stamps