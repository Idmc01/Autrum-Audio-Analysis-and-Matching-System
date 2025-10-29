# comparator/comparator_nuevo.py
from __future__ import annotations
import argparse
from dataclasses import dataclass
from typing import Tuple, Dict, Optional
import numpy as np

from atm import unpack_atm
from player import run_player

# Importamos la función de grabación+empaquetado desde build_atm.py
# (usa record_mic_mono -> compute_spectrum_frames -> pack_atm)
try:
    from build_atm import grabar_audio as build_grabar_audio
except Exception as e:
    build_grabar_audio = None
    print("[WARN] No se pudo importar build_atm.grabar_audio:", e)


# -------- Utilidades DSP --------
def _db_to_linear(S_db: np.ndarray) -> np.ndarray:
    return np.power(10.0, S_db / 20.0, dtype=np.float32)

def _estimate_f0_hps(mag: np.ndarray, F: np.ndarray, fmin: float, fmax: float, max_harm: int = 5) -> float:
    if mag.size < 8:
        return np.nan
    df = F[1] - F[0]
    if df <= 0:
        return np.nan
    lo = int(np.ceil(fmin / df)); hi = int(np.floor(fmax / df))
    lo = max(1, min(lo, mag.size - 1)); hi = max(lo + 1, min(hi, mag.size - 1))
    if hi - lo < 8:
        return np.nan
    hps = mag.copy()
    for d in range(2, max_harm + 1):
        dec = mag[::d]
        hps[:dec.size] *= dec
    idx = int(np.argmax(hps[lo:hi])) + lo
    f0 = float(F[idx])
    return f0 if np.isfinite(f0) and (fmin <= f0 <= fmax) else np.nan

def _harmonic_vector(mag: np.ndarray, F: np.ndarray, f0: float, K: int, nb: int) -> np.ndarray:
    if not np.isfinite(f0) or f0 <= 0:
        return np.zeros((K,), dtype=np.float32)
    df = F[1] - F[0]; nyq = F[-1]
    v = np.zeros((K,), dtype=np.float32)
    for k in range(1, K + 1):
        fk = k * f0
        if fk > nyq:
            break
        idx = int(round(fk / df))
        lo = max(0, idx - nb); hi = min(len(mag) - 1, idx + nb)
        v[k - 1] = float(np.max(mag[lo:hi + 1], initial=0.0))
    n = float(np.linalg.norm(v))
    if n > 0:
        v /= n
    return v

def _harmonic_matrix(S_db: np.ndarray, F: np.ndarray, f0_min: float, f0_max: float, K: int, nb: int) -> tuple[np.ndarray, np.ndarray]:
    n_frames = int(S_db.shape[0])
    H = np.zeros((n_frames, K), dtype=np.float32)
    valid = np.zeros((n_frames,), dtype=bool)
    for i in range(n_frames):
        mag = _db_to_linear(S_db[i])
        f0 = _estimate_f0_hps(mag, F, f0_min, f0_max, max_harm=5)
        hv = _harmonic_vector(mag, F, f0, K=K, nb=nb)
        H[i] = hv
        valid[i] = np.linalg.norm(hv) > 0.0
    return H, valid

def _match_by_harmonics(target_S: np.ndarray, target_F: np.ndarray, target_T: np.ndarray,
                        probe_S: np.ndarray, probe_F: np.ndarray,
                        f0_min: float = 80.0, f0_max: float = 400.0, K: int = 10, nb: int = 2) -> Tuple[float, float, int]:
    H_p, v_p = _harmonic_matrix(probe_S,  probe_F,  f0_min, f0_max, K, nb)
    H_t, v_t = _harmonic_matrix(target_S, target_F, f0_min, f0_max, K, nb)

    nP, nT = H_p.shape[0], H_t.shape[0]
    if nP == 0 or nT == 0 or nT < nP:
        return 0.0, 0.0, 0

    vp_idx = np.where(v_p)[0]
    if vp_idx.size == 0:
        return 0.0, 0.0, 0

    min_valid = max(5, int(0.4 * vp_idx.size))

    best_score = -1.0
    best_j = 0
    for j in range(0, nT - nP + 1):
        vt_slice = v_t[j:j + nP]
        both = v_p & vt_slice
        nv = int(np.count_nonzero(both))
        if nv < min_valid:
            continue
        Hp = H_p[both]
        Ht = H_t[j:j + nP][both]
        score = float(np.mean(np.sum(Hp * Ht, axis=1)))
        if score > best_score:
            best_score = score
            best_j = j

    if best_score < 0:
        return 0.0, 0.0, 0

    t_start = float(target_T[best_j])
    conf = float(max(0.0, min(1.0, best_score)) * 100.0)
    return t_start, conf, best_j

def _power_envelope(S_db: np.ndarray) -> np.ndarray:
    return np.sum(_db_to_linear(S_db), axis=1).astype(np.float32)

def _refine_by_power(target_env: np.ndarray, target_T: np.ndarray,
                     probe_env: np.ndarray, coarse_t: float,
                     search_radius_frames: Optional[int] = None) -> Tuple[float, float, int]:
    nT, nP = int(target_env.shape[0]), int(probe_env.shape[0])
    if nP < 5 or nT <= nP:
        return coarse_t, 0.0, max(0, min(int(np.searchsorted(target_T, coarse_t)), nT - nP))

    p = (probe_env - probe_env.mean()) / (probe_env.std() + 1e-8)

    j0 = int(np.searchsorted(target_T, float(coarse_t), side="left"))
    j0 = max(0, min(j0, nT - nP))

    if search_radius_frames is None:
        search_radius_frames = int(min(max(10, 2.0 * nP), 200))

    jmin = max(0, j0 - search_radius_frames)
    jmax = min(nT - nP, j0 + search_radius_frames)

    best_j = j0
    best_score = -1e9

    for j in range(jmin, jmax + 1):
        t = target_env[j:j + nP]
        t = (t - t.mean()) / (t.std() + 1e-8)
        score = float(np.dot(p, t) / nP)  # [-1, 1]
        if score > best_score:
            best_score = score
            best_j = j

    t_ref = float(target_T[best_j])
    corr = max(-1.0, min(1.0, best_score))
    conf = float((corr + 1.0) * 0.5 * 100.0)
    return t_ref, conf, best_j

def _build_trimmed_bundle(target_bundle: Dict, t_start: float) -> Dict:
    audio = target_bundle["audio"].astype(np.float32, copy=False)
    sr = int(target_bundle["sample_rate"])
    S = target_bundle["spectrum_frames"].astype(np.float32, copy=False)
    F = target_bundle["freq_bins"].astype(np.float32, copy=False)
    T = target_bundle["time_stamps"].astype(np.float32, copy=False)

    if t_start <= 0.0:
        return {"audio": audio, "sample_rate": sr, "spectrum_frames": S, "freq_bins": F, "time_stamps": T}

    mask = T >= float(t_start)
    if not np.any(mask):
        mask[-1] = True
    S_cut = S[mask]
    T_cut = T[mask] - float(t_start)
    start_idx = max(0, min(int(round(t_start * sr)), len(audio) - 1))
    audio_cut = audio[start_idx:]

    return {"audio": audio_cut, "sample_rate": sr, "spectrum_frames": S_cut, "freq_bins": F, "time_stamps": T_cut}


# -------- Proceso principal --------
@dataclass
class CompareResult:
    t_start: float
    confidence: float
    method: str

def compare_atm_files(probe_atm: str, target_atm: str,
                      f0_min: float = 80.0, f0_max: float = 400.0,
                      K: int = 10, nb: int = 2, alpha: float = 0.7,
                      play: bool = False) -> CompareResult:
    # Cargar bundles
    probe = unpack_atm(probe_atm)
    target = unpack_atm(target_atm)

    probe_S = probe["spectrum_frames"].astype(np.float32, copy=False)
    probe_F = probe["freq_bins"].astype(np.float32, copy=False)
    probe_T = probe["time_stamps"].astype(np.float32, copy=False)

    target_S = target["spectrum_frames"].astype(np.float32, copy=False)
    target_F = target["freq_bins"].astype(np.float32, copy=False)
    target_T = target["time_stamps"].astype(np.float32, copy=False)

    print(f"[Probe ] S:{probe_S.shape} F:{probe_F.shape} T:{probe_T.shape} | {probe_atm}")
    print(f"[Target] S:{target_S.shape} F:{target_F.shape} T:{target_T.shape} | {target_atm}")

    # 1) Armónicos (coarse)
    t_h, conf_h, j_h = _match_by_harmonics(target_S, target_F, target_T, probe_S, probe_F,
                                           f0_min=f0_min, f0_max=f0_max, K=K, nb=nb)
    print(f"[HARMONICS] t_start ≈ {t_h:.3f}s | confidence = {conf_h:.1f}% | frame={j_h}")

    # 2) Potencia (fine)
    probe_env  = _power_envelope(probe_S)
    target_env = _power_envelope(target_S)
    t_p, conf_p, j_p = _refine_by_power(target_env, target_T, probe_env, t_h)
    print(f"[POWER]     t_refined ≈ {t_p:.3f}s | confidence = {conf_p:.1f}% | frame={j_p}")

    # 3) Fusión
    final_conf = float(alpha * conf_h + (1.0 - alpha) * conf_p)
    t_final = float(t_p if conf_p > 0 else t_h)
    print(f"[FINAL]     t_start ≈ {t_final:.3f}s | confidence = {final_conf:.1f}% | method=hybrid")

    if play:
        bundle = _build_trimmed_bundle(target, t_final)
        run_player(bundle)

    return CompareResult(t_start=t_final, confidence=final_conf, method="hybrid")


def main():
    ap = argparse.ArgumentParser(description="Graba mic -> crea mic_probe.atm -> compara con output_test.atm")
    ap.add_argument("--probe",  default="mic_probe.atm", help="Ruta de salida para el ATM del mic (se sobrescribe).")
    ap.add_argument("--target", default="output_test.atm", help="Ruta al ATM objetivo.")
    ap.add_argument("--duration", type=float, default=2.5, help="Segundos a grabar para el probe.")
    ap.add_argument("--play", action="store_true", help="Reproducir target desde t_start.")
    ap.add_argument("--no-record", action="store_true", help="No grabar; usar el probe existente (solo comparar).")
    ap.add_argument("--f0-min", type=float, default=80.0)
    ap.add_argument("--f0-max", type=float, default=400.0)
    ap.add_argument("--K", type=int, default=10, help="Armónicos a considerar.")
    ap.add_argument("--nb", type=int, default=2,  help="±bins alrededor de k·f0.")
    ap.add_argument("--alpha", type=float, default=0.7, help="Peso de armónicos en la confianza final.")
    args = ap.parse_args()

    # Paso 1: grabar y crear mic_probe.atm (salvo que se pida --no-record)
    if not args.no_record:
        if build_grabar_audio is None:
            raise RuntimeError("No se pudo importar build_atm.grabar_audio; verifica que build_atm.py esté en la raíz.")
        print(f"[STEP] Grabando {args.duration:.2f}s y empaquetando -> {args.probe}")
        build_grabar_audio(duration=args.duration, output_path=args.probe)

    # Paso 2: comparar probe vs target
    compare_atm_files(
        probe_atm=args.probe,
        target_atm=args.target,
        f0_min=args.f0_min,
        f0_max=args.f0_max,
        K=args.K,
        nb=args.nb,
        alpha=args.alpha,
        play=args.play,
    )

if __name__ == "__main__":
    main()
