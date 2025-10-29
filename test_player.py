from atm import unpack_atm
from player import run_player

if __name__ == "__main__":
    # Ejecutar el reproductor con el archivo de prueba
    audio_bundle = unpack_atm("mic_probe.atm")
    run_player(audio_bundle)