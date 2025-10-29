import sounddevice as sd
import numpy as np
import sys
import os

class AudioPlayer:
    def __init__(self, audio: np.ndarray, sample_rate: int):
        self.audio = audio.astype(np.float32)
        self.sr = sample_rate
        self.position = 0              # índice donde está actualmente la “aguja” de reproducción.
        self.is_playing = False
        self.stream = None

    # Funcion que es llamada por sounddevice cada vez que necesita más datos
    # Outdata: Un array numpy donde debes escribir los datos de audio que se van a reproducir
    # Frames: Número de frames que se deben escribir en outdata
    # Time: Información de tiempo (no se usa aquí)
    # Status: Información de estado (puede contener errores o advertencias)
    def _callback(self, outdata, frames, time, status):
        # Manejo de errores, status contiene flags
        if status:
            print("Stream status:", status)

        # Calcular hasta dónde reproducir
        end = self.position + frames

        if end >= len(self.audio):
            # Último fragmento (rellenar con ceros si falta)
            chunk = self.audio[self.position:]
            outdata[:len(chunk), 0] = chunk
            outdata[len(chunk):, 0] = 0
            raise sd.CallbackStop()   # detener automáticamente al terminar
        else:
            chunk = self.audio[self.position:end]
            outdata[:, 0] = chunk

        # Avanzar la posición en muestras
        self.position = end

    def play(self):
        """Inicia desde el principio"""
        self.stop()
        self.position = 0
        self.stream = sd.OutputStream(
            samplerate=self.sr,
            channels=1,
            dtype="float32",
            callback=self._callback
        )
        self.stream.start()
        self.is_playing = True

    def pause(self):
        """Pausa y conserva la posición"""
        if self.stream and self.stream.active:
            self.stream.stop()
            self.is_playing = False

    def resume(self):
        """Reanuda desde la posición guardada"""
        if not self.is_playing:
            self.stream = sd.OutputStream(
                samplerate=self.sr,
                channels=1,
                dtype="float32",
                callback=self._callback
            )
            self.stream.start()
            self.is_playing = True

    def stop(self):
        """Detiene y reinicia posición"""
        if self.stream:
            self.stream.stop()
            self.stream.close()
        self.stream = None
        self.position = 0
        self.is_playing = False

    def current_time(self) -> float:
        """Devuelve el tiempo actual en segundos"""
        return self.position / self.sr
    
    
