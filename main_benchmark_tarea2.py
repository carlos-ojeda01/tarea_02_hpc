# -*- coding: utf-8 -*-
"""Benchmark Tarea 2 HPC - 5 tecnicas + medicion de energia con codecarbon.

Compara la busqueda Boyer-Moore-Horspool sobre 100M de decimales de Pi
usando cinco enfoques:

    1. Python puro        (linea base interpretada)
    2. NumPy vectorizado  (sliding-window + comparacion vectorizada)
    3. Cython secuencial  (C compilado con tipado estatico)
    4. Cython + OpenMP    (paralelismo de memoria compartida, 4 cores)
    5. JAX vectorizado    (JIT + vmap, backend CPU)
    6. Ray                (paralelismo de tareas distribuido, 4 workers)
       (en Windows/Py3.14 usa multiprocessing como fallback; en Docker
        Linux usa Ray nativo)

Para cada tecnica se mide:
    - tiempo de ejecucion (perf_counter)
    - energia estimada (codecarbon: kWh + emisiones CO2eq)
    - indice encontrado (verificacion de correccion)

Escenarios:
    A) Patron ENCONTRADO en posicion 50M (garantizado)
    B) Patron NO ENCONTRADO (peor caso, derivado del nombre del autor)
"""
import json
import os
import platform
import time
import socket
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib as mpl
import numpy as np

import search_bmh
import search_bmh_numpy
import search_bmh_jax
import search_bmh_ray
from search_bmh_ray import _HAVE_RAY as _RAY_AVAILABLE
from codecarbon import EmissionsTracker

mpl.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 12,
    "axes.titlesize": 14,
    "axes.labelsize": 12,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "figure.titlesize": 16,
    "text.color": "#111111",
    "axes.titleweight": "bold",
    "axes.labelcolor": "#111111",
    "axes.edgecolor": "#333333",
    "grid.color": "#bbbbbb",
    "grid.linestyle": "--",
    "grid.linewidth": 0.5,
})

NUM_THREADS = 4
NUM_RAY_CHUNKS = 4
PI_FILE = "pi_100m.txt"
OUT_DIR = "resultados"
os.makedirs(OUT_DIR, exist_ok=True)


# ---------- BMH Python puro (linea base) ----------
def bmh_python_pure(text, pattern):
    n, m = len(text), len(pattern)
    if m > n:
        return -1
    shift_table = {chr(i): m for i in range(256)}
    for i in range(m - 1):
        shift_table[pattern[i]] = m - 1 - i
    i = m - 1
    while i < n:
        k = 0
        while k < m and text[i - k] == pattern[m - 1 - k]:
            k += 1
        if k == m:
            return i - m + 1
        i += shift_table.get(text[i], m)
    return -1


# ---------- Wrapper de medicion con codecarbon ----------
def medir(nombre, func, *args, **kwargs):
    """Ejecuta func midiendo tiempo y energia (codecarbon por tecnica).

    Retorna (resultado, tiempo_s, energia_kwh).
    Se crea un EmissionsTracker fresco por tecnica para aislar el
    consumo de cada corrida; el coste de instanciar el tracker es
    despreciable frente al tiempo de ejecucion del benchmark.
    """
    tracker = EmissionsTracker(
        project_name="HPC-Tarea2-BMH",
        experiment_id=nombre.replace(" ", "_"),
        output_dir=OUT_DIR,
        output_file=f"emissions_{nombre.replace(' ', '_')}.csv",
        save_to_file=True,
        log_level="ERROR",
        measure_power_secs=1,
    )
    tracker.start()
    start = time.perf_counter()
    res = func(*args, **kwargs)
    elapsed = time.perf_counter() - start
    emissions = tracker.stop()  # kg CO2eq
    energia = None
    try:
        energia = float(tracker.final_emissions_data.energy_consumed)
    except Exception:
        energia = None
    return res, elapsed, energia


# ---------- Ejecucion de un escenario ----------
def run_scenario(pi_text, pattern_text, label):
    pi_bytes = pi_text.encode("ascii")
    pattern_bytes = pattern_text.encode("ascii")
    resultados = {}

    # Warm-up Cython (primera llamada puede tener overhead)
    search_bmh.bmh_cython_sequential(pi_bytes[:1000], pattern_bytes)
    # Warm-up Ray/multiprocessing pool: en Windows con spawn, crear
    # el Pool cuesta ~2 s por worker (re-importa Python + librerias).
    # Pre-creamos el pool aqui FUERA del cronometro para que las
    # mediciones posteriores reflejen solo el trabajo util.
    if not _RAY_AVAILABLE:
        _ = search_bmh_ray._get_pool(NUM_RAY_CHUNKS)

    # 1. Python puro
    res, t, e = medir("Python Puro", bmh_python_pure, pi_text, pattern_text)
    resultados["Python Puro"] = {"time": t, "energy": e, "idx": res}

    # 2. NumPy
    res, t, e = medir("NumPy", search_bmh_numpy.bmh_numpy, pi_bytes, pattern_bytes)
    resultados["NumPy"] = {"time": t, "energy": e, "idx": res}

    # 3. Cython secuencial
    res, t, e = medir("Cython Secuencial", search_bmh.bmh_cython_sequential,
                      pi_bytes, pattern_bytes)
    resultados["Cython Secuencial"] = {"time": t, "energy": e, "idx": res}

    # 4. Cython + OpenMP
    res, t, e = medir("Cython OpenMP", search_bmh.bmh_cython_openmp,
                      pi_bytes, pattern_bytes, num_threads=NUM_THREADS)
    resultados["Cython + OpenMP"] = {"time": t, "energy": e, "idx": res}

    # 5. JAX
    res, t, e = medir("JAX CPU", search_bmh_jax.bmh_jax, pi_bytes, pattern_bytes)
    resultados["JAX (CPU)"] = {"time": t, "energy": e, "idx": res}

    # 6. Ray / multiprocessing
    backend = search_bmh_ray.backend_name()
    res, t, e = medir(f"Ray {backend}", search_bmh_ray.bmh_ray,
                      pi_bytes, pattern_bytes, num_chunks=NUM_RAY_CHUNKS)
    resultados[f"Ray ({backend})"] = {"time": t, "energy": e, "idx": res}

    # Reporte por consola
    print(f"\n=== {label} ===")
    print(f"  Patron: '{pattern_text}' (len={len(pattern_text)})")
    for k, v in resultados.items():
        e_str = f"{v['energy']:.6f} kWh" if v["energy"] is not None else "n/a"
        print(f"  {k:25s}: {v['time']:.5f}s | energia={e_str} | idx={v['idx']}")

    return resultados


# ---------- Graficos ----------
PALETTE = ["#e63946", "#457b9d", "#2a9d8f", "#1d3557", "#e9c46a", "#a45ee5"]


def plot_times(resultados, title, filename):
    labels = list(resultados.keys())
    values = [resultados[k]["time"] for k in labels]
    fig, ax = plt.subplots(figsize=(11, 5.5))
    bars = ax.barh(labels, values, color=PALETTE[:len(labels)],
                   height=0.6, edgecolor="#222222")
    ax.set_xlabel("Tiempo (segundos)")
    ax.set_title(title)
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)
    max_val = max(values) if values else 0.0
    for bar in bars:
        w = bar.get_width()
        ax.text(w + max_val * 0.01, bar.get_y() + bar.get_height() / 2,
                f"{w:.5f} s", va="center", ha="left", fontweight="bold")
    plt.tight_layout()
    fig.savefig(filename, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_energy(resultados, title, filename):
    labels, values = [], []
    for k, v in resultados.items():
        if v["energy"] is not None:
            labels.append(k)
            values.append(v["energy"] * 1000.0)  # a Wh para legibilidad
    if not labels:
        print(f"  [aviso] sin datos de energia para {title}")
        return
    fig, ax = plt.subplots(figsize=(11, 5.5))
    bars = ax.barh(labels, values, color=PALETTE[:len(labels)],
                   height=0.6, edgecolor="#222222")
    ax.set_xlabel("Energía estimada (Wh)")
    ax.set_title(title)
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)
    max_val = max(values) if values else 0.0
    for bar in bars:
        w = bar.get_width()
        ax.text(w + max_val * 0.01, bar.get_y() + bar.get_height() / 2,
                f"{w:.6f} Wh", va="center", ha="left", fontweight="bold")
    plt.tight_layout()
    fig.savefig(filename, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_speedup(resultados, title, filename):
    base = resultados["Python Puro"]["time"]
    labels = list(resultados.keys())
    values = [base / resultados[k]["time"] for k in labels]
    fig, ax = plt.subplots(figsize=(11, 5.5))
    bars = ax.barh(labels, values, color=PALETTE[:len(labels)],
                   height=0.6, edgecolor="#222222")
    ax.set_xlabel("Speedup (× vs Python puro)")
    ax.set_title(title)
    ax.grid(axis="x", alpha=0.25)
    ax.set_axisbelow(True)
    max_val = max(values) if values else 0.0
    for bar in bars:
        w = bar.get_width()
        ax.text(w + max_val * 0.01, bar.get_y() + bar.get_height() / 2,
                f"{w:.2f}x", va="center", ha="left", fontweight="bold")
    ax.set_xscale("log")
    plt.tight_layout()
    fig.savefig(filename, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_combined_energy(escA, escB, filename):
    labels = list(escA.keys())
    a_vals = [escA[k]["energy"] * 1000.0 if escA[k]["energy"] else 0 for k in labels]
    b_vals = [escB[k]["energy"] * 1000.0 if escB[k]["energy"] else 0 for k in labels]
    y = np.arange(len(labels))
    h = 0.35
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.barh(y - h/2, a_vals, height=h, color="#457b9d", label="Encontrado (A)", edgecolor="#222")
    ax.barh(y + h/2, b_vals, height=h, color="#e63946", label="No encontrado (B)", edgecolor="#222")
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlabel("Energía estimada (Wh)")
    ax.set_title("Consumo energético por técnica: Escenario A vs B")
    ax.legend()
    ax.grid(axis="x", alpha=0.25)
    plt.tight_layout()
    fig.savefig(filename, dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_combined_speedup(escA, escB, filename):
    baseA = escA["Python Puro"]["time"]
    baseB = escB["Python Puro"]["time"]
    labels = list(escA.keys())
    a_vals = [baseA / escA[k]["time"] for k in labels]
    b_vals = [baseB / escB[k]["time"] for k in labels]
    y = np.arange(len(labels))
    h = 0.35
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.barh(y - h/2, a_vals, height=h, color="#2a9d8f", label="Encontrado (A)", edgecolor="#222")
    ax.barh(y + h/2, b_vals, height=h, color="#1d3557", label="No encontrado (B)", edgecolor="#222")
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlabel("Speedup (× vs Python puro, log)")
    ax.set_title("Speedup por técnica: Escenario A vs B")
    ax.legend()
    ax.grid(axis="x", alpha=0.25)
    ax.set_xscale("log")
    plt.tight_layout()
    fig.savefig(filename, dpi=300, bbox_inches="tight")
    plt.close(fig)


# ---------- Main ----------
def main():
    print("=" * 70)
    print("Benchmark Tarea 2 HPC - 5 tecnicas + energia (codecarbon)")
    print("=" * 70)
    print(f"  Plataforma    : {platform.system()} {platform.release()}")
    print(f"  Python        : {platform.python_version()}")
    print(f"  CPU           : {platform.processor()}")
    print(f"  Maquina       : {socket.gethostname()}")
    print(f"  Cores (logico): {os.cpu_count()}")
    print(f"  Backend JAX   : {search_bmh_jax.jax_backend().upper()}")
    print(f"  Backend Ray   : {search_bmh_ray.backend_name().upper()}")
    print(f"  Threads OpenMP: {NUM_THREADS}")
    print(f"  Chunks Ray    : {NUM_RAY_CHUNKS}")
    print("=" * 70)

    with open(PI_FILE, "r", encoding="utf-8") as f:
        pi_text = f.read()
    print(f"Dataset cargado: {len(pi_text):,} digitos de Pi")

    # Configurar codecarbon (datos del entorno para el informe)
    # (los trackers se crean por-tecnica dentro de medir())

    # Escenario A: patron encontrado garantizado
    known_pos = 50_000_000
    pattern_found = pi_text[known_pos:known_pos + 20]
    escA = run_scenario(pi_text, pattern_found,
                        "ESCENARIO A: PATRON ENCONTRADO @ 50M")

    # Escenario B: patron no encontrado (derivado del nombre del autor)
    nombre = "Carlos Ojeda"
    pattern_notfound = "".join(str(ord(c)) for c in nombre)
    escB = run_scenario(pi_text, pattern_notfound,
                        "ESCENARIO B: PATRON NO ENCONTRADO (peor caso)")

    # ---- Graficos ----
    plot_times(escA, "Escenario A: Tiempo de ejecución (patrón encontrado @ 50M)",
               os.path.join(OUT_DIR, "t2_tiempo_A.png"))
    plot_times(escB, "Escenario B: Tiempo de ejecución (patrón NO encontrado)",
               os.path.join(OUT_DIR, "t2_tiempo_B.png"))
    plot_energy(escA, "Escenario A: Energía estimada (codecarbon)",
                os.path.join(OUT_DIR, "t2_energia_A.png"))
    plot_energy(escB, "Escenario B: Energía estimada (codecarbon)",
                os.path.join(OUT_DIR, "t2_energia_B.png"))
    plot_speedup(escA, "Escenario A: Speedup vs Python puro",
                 os.path.join(OUT_DIR, "t2_speedup_A.png"))
    plot_speedup(escB, "Escenario B: Speedup vs Python puro",
                 os.path.join(OUT_DIR, "t2_speedup_B.png"))
    plot_combined_energy(escA, escB, os.path.join(OUT_DIR, "t2_energia_combined.png"))
    plot_combined_speedup(escA, escB, os.path.join(OUT_DIR, "t2_speedup_combined.png"))

    # ---- Tabla resumen consolidada ----
    resumen = {
        "entorno": {
            "plataforma": f"{platform.system()} {platform.release()}",
            "python": platform.python_version(),
            "cpu": platform.processor(),
            "hostname": socket.gethostname(),
            "cores": os.cpu_count(),
            "jax_backend": search_bmh_jax.jax_backend(),
            "ray_backend": search_bmh_ray.backend_name(),
            "num_threads_openmp": NUM_THREADS,
            "num_chunks_ray": NUM_RAY_CHUNKS,
        },
        "escenario_A_encontrado": escA,
        "escenario_B_no_encontrado": escB,
    }
    with open(os.path.join(OUT_DIR, "resultados.json"), "w", encoding="utf-8") as f:
        json.dump(resumen, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 70)
    print("RESULTADOS GUARDADOS en carpeta 'resultados/':")
    for fn in sorted(os.listdir(OUT_DIR)):
        print(f"  - {fn}")
    print("=" * 70)


if __name__ == "__main__":
    main()