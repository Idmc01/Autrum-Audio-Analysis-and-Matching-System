import base64, io, os, traceback
import soundfile as sf
import numpy as np

from analyzer.dsp import compute_spectrum_frames
from analyzer.types import AudioData
from atm import pack_atm
from comparator.comparator_nuevo import compare_atm_files  # lógica avanzada
from server.models import AudioEntry
from server.schemas import SearchResult


def compare_with_database(audio_b64: str, db, top_k: int = 5):
    try:
        # 1. Decodificar audio recibido
        wav_bytes = base64.b64decode(audio_b64)
        data, sr = sf.read(io.BytesIO(wav_bytes), dtype="float32", always_2d=True)
        mono = data.mean(axis=1).astype(np.float32)
        print(f"[DEBUG] Audio recibido: sr={sr}, samples={len(mono)}")

        # 2. Crear ATM temporal para el probe
        probe_path = "data/tmp_probe.atm"
        spectrum, freq_bins, time_stamps = compute_spectrum_frames(
            AudioData(samples=mono, sample_rate=sr),
            nfft=2048,
            hop=512,
        )
        pack_atm(
            output_atm_path=probe_path,
            audio=AudioData(samples=mono, sample_rate=sr),
            spectrum_frames=spectrum,
            freq_bins=freq_bins,
            time_stamps=time_stamps,
            nfft=2048,
            hop=512,
            window="hann",
            mode="batch",
        )
        print(f"[DEBUG] Probe ATM creado en {probe_path}")

        # 3. Comparar contra cada entrada en DB
        results = []
        for entry in db.query(AudioEntry).all():
            atm_path = entry.zarr_path.replace(".zarr", ".atm")
            print(f"[DEBUG] Revisando entry {entry.id} -> atm_path={atm_path}")

            if not os.path.exists(atm_path):
                print(f"[WARN] No existe {atm_path}, saltando")
                continue

            cmp = compare_atm_files(probe_atm=probe_path, target_atm=atm_path, play=False)
            print(f"[DEBUG] Comparación con {atm_path}: conf={cmp.confidence:.2f}")

            results.append(
                SearchResult(
                    id=entry.id,
                    name=entry.name,
                    description=entry.description,
                    confidence=cmp.confidence,
                    audio_base64=audio_b64,
                )
            )

        # 4. Ordenar por confianza y devolver top_k
        results.sort(key=lambda r: r.confidence, reverse=True)
        return results[:top_k]

    except Exception as e:
        print("[ERROR] en compare_with_database:", e)
        traceback.print_exc()
        return []
