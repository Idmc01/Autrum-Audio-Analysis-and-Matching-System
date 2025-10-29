# reset_and_test.py
import os
import sqlite3
import requests
import glob

DB_PATH = "metadata.db"
API_URL = "http://127.0.0.1:8000"

def reset_database():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"[RESET] Eliminada base de datos {DB_PATH}")
    else:
        print(f"[RESET] No existía {DB_PATH}, nada que borrar.")

def build_test_atms():
    """
    Usa los WAV de tests/samples/ y genera .atm en data/zarr/
    """
    os.makedirs("data/zarr", exist_ok=True)
    wav_files = glob.glob("tests/samples/*.wav")

    atms = []
    for i, wav in enumerate(wav_files[:3]):  # solo los 3 primeros para pruebas rápidas
        out_path = f"data/zarr/test_{i}.atm"
        cmd = f"python build_atm.py --input {wav} --output {out_path}"
        print(f"[BUILD] {cmd}")
        ret = os.system(cmd)
        if ret == 0 and os.path.exists(out_path):
            atms.append((wav, out_path))
        else:
            print(f"[WARN] Falló al generar {out_path}")
    return atms

def store_atms(atms):
    """
    Inserta los ATMs en el servidor vía /api/store
    """
    for i, (wav, atm) in enumerate(atms):
        with open(wav, "rb") as f:
            files = {"file": (os.path.basename(wav), f, "audio/wav")}
            data = {"name": f"audio_{i}", "description": f"Prueba {i}"}
            r = requests.post(f"{API_URL}/api/store", files=files, data=data)
        print(f"[STORE] {wav} -> status={r.status_code}, resp={r.text}")

def test_search():
    """
    Ejecuta una búsqueda enviando el mismo WAV como probe
    """
    wav = "tests/samples/tone_440.wav"  # usa uno de tus audios de ejemplo
    if not os.path.exists(wav):
        print("[SKIP] No existe tone_440.wav para search test.")
        return
    with open(wav, "rb") as f:
        files = {"file": ("probe.wav", f, "audio/wav")}
        r = requests.post(f"{API_URL}/api/search", files=files)
    print(f"[SEARCH] status={r.status_code}, resp={r.text}")

if __name__ == "__main__":
    reset_database()
    atms = build_test_atms()
    if atms:
        store_atms(atms)
        test_search()
    else:
        print("[ABORT] No se generaron ATMs de prueba.")
