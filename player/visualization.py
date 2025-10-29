# visualization.py
from matplotlib.animation import FuncAnimation
import numpy as np
import matplotlib.pyplot as plt

from player.audio import AudioPlayer
from atm import unpack_atm

class PlayerViz:
    def __init__(self, audio_signal, sample_rate, spectrum_frames, frequency_bins, time_stamps, time_span=1.5):
        """
        Inicializa el visualizador del reproductor de audio.
        
        Args:
            audio_signal: Array numpy con la señal de audio
            sample_rate: Frecuencia de muestreo en Hz
            spectrum_frames: Matriz del espectrograma (n_frames x n_bins)
            frequency_bins: Array con las frecuencias correspondientes a cada bin
            time_stamps: Array con los timestamps de cada frame
            time_span: Ancho de la ventana de tiempo en segundos para la visualización de la onda
        """
        # Almacenar los datos de audio y sus parámetros
        self.audio_signal = audio_signal
        self.sample_rate = sample_rate
        self.spectrum_frames = spectrum_frames
        self.frequency_bins = frequency_bins
        self.time_stamps = time_stamps
        self.time_span = time_span  # Ancho de ventana en segundos para la visualización de la onda

        # Crear la figura con dos subplots: señal temporal arriba, espectrograma abajo
        self.figure, (self.axis_time, self.axis_frequency) = plt.subplots(
            2, 1, figsize=(10, 6), constrained_layout=True
        )

        # Configurar la visualización de la señal en el dominio del tiempo
        self.time_axis_audio = np.arange(len(audio_signal), dtype=np.float32) / float(sample_rate)
        (self.line_time_domain,) = self.axis_time.plot(self.time_axis_audio, self.audio_signal, lw=0.8)
        self.cursor_time_domain = self.axis_time.axvline(0.0, ls="--", lw=1.0)

        # Configurar etiquetas y formato del gráfico temporal
        self.axis_time.set_title("Señal en el tiempo")
        self.axis_time.set_xlabel("Tiempo [s]")
        self.axis_time.set_ylabel("Amplitud")
        self.axis_time.margins(x=0)

        # Configurar el espectrograma
        # Nota: spectrum_frames es (n_frames x n_bins), pero imshow necesita (freq x time)
        # Por eso usamos .T para transponer la matriz
        self.spectrogram_image = self.axis_frequency.imshow(
            self.spectrum_frames.T,
            origin="lower",
            aspect="auto",
            extent=[self.time_stamps[0], self.time_stamps[-1], self.frequency_bins[0], self.frequency_bins[-1]]
        )
        self.cursor_spectrogram = self.axis_frequency.axvline(0.0, color="w", ls="--", lw=1.0)
        
        # Configurar etiquetas y formato del espectrograma
        self.axis_frequency.set_title("Espectrograma (dB)")
        self.axis_frequency.set_xlabel("Tiempo [s]")
        self.axis_frequency.set_ylabel("Frecuencia [Hz]")
        self.figure.colorbar(self.spectrogram_image, ax=self.axis_frequency, label="Magnitud [dB]")

        # Establecer los límites iniciales para la ventana de tiempo centrada en el inicio
        self._set_time_window(0.0)

    def _clamp(self, minimum_value, current_value, maximum_value):
        """
        Limita un valor entre un mínimo y máximo.
        
        Args:
            minimum_value: Valor mínimo permitido
            current_value: Valor actual a limitar
            maximum_value: Valor máximo permitido
            
        Returns:
            Valor limitado entre minimum_value y maximum_value
        """
        return max(minimum_value, min(current_value, maximum_value))

    def _set_time_window(self, time_center: float):
        """
        Establece la ventana de tiempo visible en el gráfico de la señal temporal.
        
        Args:
            time_center: Tiempo central en segundos alrededor del cual centrar la ventana
        """
        window_span = self.time_span
        
        # Calcular el tiempo de inicio de la ventana, asegurando que no se salga de los límites
        time_start = self._clamp(
            self.time_axis_audio[0], 
            time_center - window_span/2, 
            self.time_axis_audio[-1] - window_span/2
        )
        time_end = time_start + window_span
        
        # Aplicar los nuevos límites al eje de tiempo
        self.axis_time.set_xlim(time_start, time_end)

    def update(self, current_time: float):
        """
        Actualiza la visualización con la posición actual de reproducción.
        Debe ser llamada periódicamente con el tiempo actual del reproductor.
        
        Args:
            current_time: Tiempo actual de reproducción en segundos
        """
        # Limitar el tiempo actual a los límites válidos del audio
        current_time = self._clamp(self.time_axis_audio[0], current_time, self.time_axis_audio[-1])
        
        # Actualizar la posición del cursor en la señal temporal
        self.cursor_time_domain.set_xdata([current_time, current_time])
        
        # Centrar la ventana de tiempo en la posición actual
        self._set_time_window(current_time)
        
        # Actualizar la posición del cursor en el espectrograma
        self.cursor_spectrogram.set_xdata([current_time, current_time])
        
        # Redibujar la figura de manera eficiente
        self.figure.canvas.draw_idle()

    def zoom_time(self, zoom_factor: float):
        """
        Ajusta el nivel de zoom temporal en la visualización de la señal.
        
        Args:
            zoom_factor: Factor de zoom (>1 para alejar, <1 para acercar)
        """
        # Aplicar el factor de zoom y limitar entre valores razonables
        self.time_span = max(0.2, min(10.0, self.time_span * zoom_factor))

    def zoom_freq(self, frequency_minimum=None, frequency_maximum=None):
        """
        Ajusta el rango de frecuencias visible en el espectrograma.
        
        Args:
            frequency_minimum: Frecuencia mínima a mostrar (Hz). Si es None, usa el mínimo disponible
            frequency_maximum: Frecuencia máxima a mostrar (Hz). Si es None, usa el máximo disponible
        """
        # Establecer valores por defecto si no se proporcionan
        frequency_minimum = self.frequency_bins[0] if frequency_minimum is None else max(self.frequency_bins[0], frequency_minimum)
        frequency_maximum = self.frequency_bins[-1] if frequency_maximum is None else min(self.frequency_bins[-1], frequency_maximum)
        
        # Aplicar el zoom solo si el rango es válido
        if frequency_maximum > frequency_minimum:
            self.axis_frequency.set_ylim(frequency_minimum, frequency_maximum)
            self.figure.canvas.draw_idle()
    
    
def run_player(audio_bundle):
    """
    Ejecuta el reproductor de audio con visualización en tiempo real.
    
    Args:
        audio_bundle: Diccionario con los datos cargados desde un archivo .atm
    """
    # Cargar el archivo ATM con todos los datos del análisis
    audio_signal = audio_bundle["audio"]
    sample_rate = audio_bundle["sample_rate"]
    spectrum_frames = audio_bundle["spectrum_frames"]
    frequency_bins = audio_bundle["freq_bins"]
    time_stamps = audio_bundle["time_stamps"]

    # Crear el motor de reproducción de audio
    audio_player = AudioPlayer(audio_signal, sample_rate)

    # Crear el sistema de visualización
    audio_visualizer = PlayerViz(audio_signal, sample_rate, spectrum_frames, frequency_bins, time_stamps, time_span=1.5)

    # Configurar los controles por teclado
    def on_key_press(keyboard_event):
        """
        Maneja los eventos de teclado para controlar la reproducción y visualización.
        
        Controles disponibles:
        - Espacio: Play/Pausa
        - 's': Stop
        - '1': Zoom temporal (acercar)
        - '2': Zoom temporal (alejar)  
        - '3': Zoom frecuencial (acercar)
        - '4': Zoom frecuencial (alejar/reset)
        """
        if keyboard_event.key == " ":
            # Alternar entre reproducción y pausa
            if audio_player.is_playing:
                audio_player.pause()
            else:
                audio_player.resume()
        elif keyboard_event.key == "p":
            # Detener reproducción y resetear visualización
            audio_player.stop()
            audio_visualizer.update(0.0)
        elif keyboard_event.key == "1":
            # Zoom temporal: acercar (ventana más pequeña)
            audio_visualizer.zoom_time(0.8)
        elif keyboard_event.key == "2":
            # Zoom temporal: alejar (ventana más grande)
            audio_visualizer.zoom_time(1.25)
        elif keyboard_event.key == "3":
            # Zoom frecuencial: mostrar solo frecuencias bajas
            current_frequency_limits = audio_visualizer.axis_frequency.get_ylim()
            middle_frequency = (current_frequency_limits[0] + current_frequency_limits[1]) / 2
            audio_visualizer.zoom_freq(frequency_bins[0], max(frequency_bins[0]+1000, middle_frequency))
        elif keyboard_event.key == "4":
            # Zoom frecuencial: mostrar todo el rango de frecuencias
            audio_visualizer.zoom_freq(frequency_bins[0], frequency_bins[-1])
    
    audio_visualizer.figure.canvas.mpl_connect("key_press_event", on_key_press)

    def update_visualization_frame(frame_number):
        """
        Función que se ejecuta periódicamente para actualizar la visualización.
        Se llama aproximadamente 30 veces por segundo para mantener la visualización sincronizada.
        
        Args:
            frame_number: Número de frame de la animación (no se usa, requerido por FuncAnimation)
            
        Returns:
            Lista vacía (requerida por FuncAnimation para el modo blit)
        """
        current_playback_time = audio_player.current_time()
        audio_visualizer.update(current_playback_time)
        return []

    # Crear la animación que actualiza la visualización periódicamente
    visualization_animation = FuncAnimation(
        audio_visualizer.figure, 
        update_visualization_frame, 
        interval=33,  # 33ms = aproximadamente 30 fps
        blit=False
    )

    # Iniciar la reproducción del audio
    audio_player.play()
    
    # Mostrar la interfaz gráfica 
    plt.show()