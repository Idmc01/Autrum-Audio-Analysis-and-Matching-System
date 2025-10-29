#!/usr/bin/env python3
"""
Ejemplo de uso del analizador de audio
"""

import numpy as np
from analyzer.io_audio import load_wav_as_mono, record_mic_mono
from analyzer.dsp import compute_spectrum_frames
from atm import pack_atm

def grabar_audio(duration: float = 5.0, output_path: str = "output_test.atm"):

    """Ejemplo completo de análisis de audio"""
    
    # 1. Grabar desde micrófono
    try:
        audio = record_mic_mono(duration)  # Graba 'duration' segundos desde el micrófono
        print(f"Audio cargado: {audio.samples.shape[0]} muestras a {audio.sample_rate} Hz")
        print(f"Duración: {audio.samples.shape[0] / audio.sample_rate:.2f} segundos")
    except Exception as e:
        print(f"Error cargando audio: {e}")
        return
    
    # 2. Configurar parámetros FFT
    nfft = 2048      # Tamaño ventana FFT
    hop = 512        # Salto entre ventanas (25% overlap)
    window = "hann"  # Tipo de ventana
    
    # 3. Calcular espectrograma
    try:
        spectrum_frames, freq_bins, time_stamps = compute_spectrum_frames(
            audio=audio,
            nfft=nfft, 
            hop=hop,
            window=window
        )
        
        print(f"Espectrograma calculado:")
        print(f"  - Frames: {spectrum_frames.shape[0]}")
        print(f"  - Bins de frecuencia: {spectrum_frames.shape[1]}")
        print(f"  - Rango frecuencias: {freq_bins[0]:.1f} - {freq_bins[-1]:.1f} Hz")
        print(f"  - Duración: {time_stamps[-1]:.2f} segundos")
        
    except Exception as e:
        print(f"Error en análisis espectral: {e}")
        return
    
    # 4. Empaquetar en archivo .atm
    try:
     #   output_path = "mic_probe.atm"
        pack_atm(
            output_atm_path=output_path,
            audio=audio,
            spectrum_frames=spectrum_frames,
            freq_bins=freq_bins,
            time_stamps=time_stamps,
            nfft=nfft,
            hop=hop,
            window=window,
            mode="batch"
        )
        print(f"Archivo .atm creado: {output_path}")
        
    except Exception as e:
        print(f"Error empaquetando: {e}")


def desde_wav(filename="dual_tone.wav"):
    """Ejemplo completo de análisis de audio"""

    # 1. Cargar audio desde WAV
    try:
        audio = load_wav_as_mono(f"tests/samples/{filename}")
        print(f"Audio cargado: {audio.samples.shape[0]} muestras a {audio.sample_rate} Hz")
        print(f"Duración: {audio.samples.shape[0] / audio.sample_rate:.2f} segundos")
    except Exception as e:
        print(f"Error cargando audio: {e}")
        return
    
    # 2. Configurar parámetros FFT
    nfft = 2048      # Tamaño ventana FFT
    hop = 512        # Salto entre ventanas (25% overlap)
    window = "hann"  # Tipo de ventana
    
    # 3. Calcular espectrograma
    try:
        spectrum_frames, freq_bins, time_stamps = compute_spectrum_frames(
            audio=audio,
            nfft=nfft, 
            hop=hop,
            window=window
        )
        
        print(f"Espectrograma calculado:")
        print(f"  - Frames: {spectrum_frames.shape[0]}")
        print(f"  - Bins de frecuencia: {spectrum_frames.shape[1]}")
        print(f"  - Rango frecuencias: {freq_bins[0]:.1f} - {freq_bins[-1]:.1f} Hz")
        print(f"  - Duración: {time_stamps[-1]:.2f} segundos")
        
    except Exception as e:
        print(f"Error en análisis espectral: {e}")
        return
    
    # 4. Empaquetar en archivo .atm
    try:
        output_path = "output_test.atm"
        pack_atm(
            output_atm_path=output_path,
            audio=audio,
            spectrum_frames=spectrum_frames,
            freq_bins=freq_bins,
            time_stamps=time_stamps,
            nfft=nfft,
            hop=hop,
            window=window,
            mode="batch"
        )
        print(f"Archivo .atm creado: {output_path}")
        
    except Exception as e:
        print(f"Error empaquetando: {e}")

if __name__ == "__main__":
    print("1: Grabar audio desde micrófono")
    print("2: Cargar audio desde archivo WAV")
    opcion = input()
    if opcion.strip() == '1':
        duration = input("Duración de la grabación en segundos (default 5): ")
        grabar_audio(duration=float(duration) if duration else 5.0)
    else:
        filename = input("Nombre del archivo WAV a cargar (default 'dual_tone.wav'): ")
        desde_wav(filename=filename if filename else "dual_tone.wav")
