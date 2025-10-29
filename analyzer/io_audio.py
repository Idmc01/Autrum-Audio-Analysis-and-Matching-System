# Lee un WAV y devuelve audio mono float32 en [-1, 1] con sample_rate
# Grabar con microfono por duracion fija y devolver lo mismo
from typing import Optional, Tuple

import numpy as np
import soundfile as sf
import sounddevice as sd

from .types import AudioData, MicInputSettings
from .config import (
    DEFAULT_WAV_MIXDOWN_MONO,
    validate_sample_rate,
    validare_blocksize,
    validate_duration_seconds
)

# Utilidades tmp minimas

def _to_mono_float32(data: np.ndarray) -> np.ndarray:
    """
    Nos asegura salida mono en [-1, 1]
    """
    if data.ndim == 1:
        mono = data.astype(np.float32, copy=False)
    elif data.ndim == 2:
        mono = data.mean(axis=1).astype(np.float32, copy=False)
    else:
        raise ValueError(f"Formato de audio no soportado (ndim={data.ndim})")
    return mono

# Lectura WAV
def load_wav_as_mono(path: str, mixdown_mono: bool = DEFAULT_WAV_MIXDOWN_MONO) -> AudioData:
    """
    Lee WAV y devuelve AudioData con muestras mono
    - WAV estereo y mixdown_mono = Treu, mono promediendando canales
    - WAV es mono, retorna como vector 1D
    """

    if not path or not isinstance(path, str):
        raise ValueError("Path invalida (se espera str)")
    
    # always_2d, retorna [n_sample, n_channels]
    data, sample_rate = sf.read(path, dtype="float32", always_2d=True)

    if data.shape[1] == 1:
        #aplana a 1D
        mono = data[:, 0]
    else:
        if mixdown_mono:
            mono = data.mean(axis=1).astype(np.float32, copy=False)
        else:
            raise ValueError(
                "WAV muticanal y mixdown_mono=False"
                "Solo entrega audio mono. Activa mixdown_mono o implementa manejo multicanal"
            )
    return AudioData(samples=mono, sample_rate=int(sample_rate))

# Captura de audio por MIC
def record_mic_mono(duration_seconds:float, settings: Optional[MicInputSettings] = None) -> AudioData:
    """
    Graba audio mono desde el micrófono durante 'duration_seconds' y devuelve AudioData.
    - Salida: float32 en [-1, 1], sample_rate = settings.sample_rate.
    - Linux: usa el dispositivo por defecto si settings.device es None.
    """
    if settings is None:
        settings = MicInputSettings() # Defaults

    validate_duration_seconds(duration_seconds)
    validate_sample_rate(settings.sample_rate)
    validare_blocksize(settings.blocksize)

    frames = int(round(duration_seconds * settings.sample_rate))
    if frames <= 0:
        raise ValueError(
            f"Duracion insuficiente para sample_rate={settings.sample_rate}: frames={frames}"
        )

    data = sd.rec(
        frames=frames,
        samplerate=settings.sample_rate,
        channels=1,
        dtype="float32",
        device= settings.device
    )
    sd.wait() # bLOQUE HASTA TERMINAR EL REC DEL AUDIO

    mono = data.reshape(-1).astype(np.float32, copy=False)
    return AudioData(samples=mono, sample_rate=settings.sample_rate)
