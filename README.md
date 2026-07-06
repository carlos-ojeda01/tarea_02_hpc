# Tarea 2 — HPC: Benchmarking Boyer-Moore-Horspool con 5 técnicas + energía + Docker

> **Curso:** Computación de Alto Rendimiento (HPC) — Magíster en Informática
> **Autor:** Carlos Ojeda
> **Fecha:** Julio 2026
> **Artículo IEEE:** [`articulo_ieee.md`](articulo_ieee.md) / [`articulo_ieee.pdf`](articulo_ieee.pdf)

## Resumen

Este proyecto evalúa y compara **cinco enfoques de computación de alto rendimiento**
para la búsqueda exacta de patrones sobre **100 millones de decimales de π**
usando el algoritmo **Boyer-Moore-Horspool (BMH)**:

| # | Técnica | Descripción |
|---|---------|-------------|
| 1 | **Python puro** | Línea base interpretada |
| 2 | **NumPy** | Sliding-window vectorizado |
| 3 | **Cython secuencial** | Compilación a C con tipado estático |
| 4 | **Cython + OpenMP** | Paralelismo de memoria compartida (4 threads) |
| 5 | **JAX** | Vectorización + JIT (backend CPU) |
| 6 | **Ray** | Paralelismo de tareas distribuido (4 chunks) |

Para cada técnica se miden **tiempo de ejecución** y **consumo energético estimado**
(con `codecarbon`), en dos escenarios:

- **A:** patrón encontrado en posición conocida (50 M)
- **B:** patrón inexistente (peor caso, derivado del nombre del autor)

Toda la aplicación se empaqueta en un **contenedor Docker multiplataforma**
para garantizar reproducibilidad.

## Resultados destacados

| Técnica | Speedup A | Speedup B | Energía (Wh) |
|---------|----------:|----------:|-------------:|
| Python Puro | 1.00× | 1.00× | 0.010 / 0.024 |
| NumPy | 0.50× | 0.38× | 0.027 / 0.018 |
| Cython Secuencial | 33.6× | 33.3× | 0.007 / 0.007 |
| **Cython + OpenMP** | **48.7×** | **105.6×** | **0.007 / 0.007** |
| JAX (CPU) | 2.12× | 1.61× | 0.008 / 0.011 |
| Ray/multiproc+SHM | 6.18× | 12.16× | 0.007 / 0.007 |

**Ganador:** Cython+OpenMP — máximo speedup y mínimo consumo energético.
**Hallazgo:** NumPy es más lento que Python puro (la heurística de saltos
de BMH no es vectorizable sin perder su ventaja sublineal).
**Ray** logra 6–12× gracias a memoria compartida (zero-copy) y Pool persistente.

## Estructura del repositorio

```
tarea_02_hpc/
├── README.md                 # Este archivo
├── articulo_ieee.md          # Artículo IEEE (fuente Markdown)
├── articulo_ieee.pdf         # Artículo IEEE (PDF, 5 páginas)
├── referencias.bib           # BibTeX con 18 referencias verificadas
├── REPLICACION_Docker.md     # Guía detallada de replicación con Docker
├── .gitignore
│
├── search_bmh.pyx            # Cython: BMH secuencial + OpenMP
├── search_bmh_numpy.py       # NumPy: sliding-window vectorizado
├── search_bmh_jax.py         # JAX: vmap + JIT (backend CPU)
├── search_bmh_ray.py         # Ray + SharedMemory (fallback multiprocessing)
├── setup.py                  # setup.py multiplataforma (MSVC / GCC)
├── generate_pi.py            # Descarga 100M de decimales de Pi
├── main_benchmark_tarea2.py  # Orquestador: 5 técnicas + codecarbon
├── generar_pdf_ieee.py       # Script generador del PDF IEEE
│
├── requirements.txt          # Dependencias Python (para Docker)
├── Dockerfile                # Imagen multi-stage (Python 3.11 + GCC + OpenMP)
├── docker-compose.yml        # Orquestación con volume + cpus=4
├── .dockerignore             # Exclusiones del contexto de build
├── escenarios_docker.ps1     # Script: image / tar / save-load / Ray nativo
│
└── resultados/               # Salidas del benchmark real
    ├── resultados.json       # Datos crudos (tiempo, energía, índice)
    ├── consola_log.txt       # Log de ejecución
    ├── emissions_*.csv       # CSV de codecarbon por técnica
    ├── t2_tiempo_*.png       # Gráficos de tiempo
    ├── t2_energia_*.png      # Gráficos de energía
    └── t2_speedup_*.png      # Gráficos de speedup (log)
```

> **Nota:** El dataset `pi_100m.txt` (100 MB) **no se incluye en el repo**.
> Se descarga automáticamente al construir la imagen Docker o al ejecutar
> `python generate_pi.py` localmente.

---

## Cómo ejecutar

### Opción 1: Docker (recomendada, reproducible)

Esta es la forma más simple. No necesitas instalar Python, Cython, ni
ninguna dependencia — Docker se encarga de todo.

**Requisitos:** Docker Desktop instalado y corriendo
([instalar Docker](https://www.docker.com/products/docker-desktop)).

```powershell
# 1. Clonar o descargar este repositorio
git clone https://github.com/carlos-ojeda01/tarea_02_hpc.git
cd tarea_02_hpc

# 2. Construir la imagen Docker (5-15 min la primera vez)
#    Descarga Python 3.11 + GCC + dependencias, compila Cython, descarga Pi
docker build -t hpc-tarea2-bmh:latest .

# 3. Ejecutar el benchmark dentro del contenedor (2 min)
#    Los resultados se guardan en ./resultados/ del host
docker run --rm -v ${PWD}\resultados:/app/resultados --cpus=4 hpc-tarea2-bmh:latest
```

**Qué hace Docker automáticamente:**
1. Instala Python 3.11 + GCC + `libgomp1` (OpenMP runtime)
2. Instala Cython, NumPy, JAX, Ray, codecarbon, matplotlib
3. Compila `search_bmh.pyx` → `search_bmh.cpython-311-x86_64-linux-gnu.so` con `-fopenmp`
4. Descarga los 100M de decimales de π desde el MIT
5. Ejecuta el benchmark completo (5 técnicas × 2 escenarios + energía)
6. Guarda resultados (JSON, PNG, CSV) en `./resultados/`

**Diferencia clave:** dentro del contenedor Linux con Python 3.11, **Ray
corre nativo** (no como fallback multiprocessing), porque Ray sí tiene
wheels publicados para Python 3.11 en Linux.

#### Escenarios Docker adicionales (tar / save-load)

```powershell
# TAR: auditar el filesystem de la imagen (sin correrla)
docker build -o type=tar,dest=hpc-tarea2-bmh.tar .

# SAVE: exportar la imagen a un archivo portable (para otra máquina)
docker save -o hpc-tarea2-bmh-image.tar hpc-tarea2-bmh:latest

# LOAD: restaurar la imagen desde el archivo (en otra máquina sin internet)
docker load -i hpc-tarea2-bmh-image.tar

# Verificar backend Ray nativo (debe imprimir "ray", no "multiprocessing+SHM")
docker run --rm hpc-tarea2-bmh:latest python -c "import search_bmh_ray; print(search_bmh_ray.backend_name())"
```

#### Con docker-compose (alternativa)

```powershell
docker compose up --build
```

Ver [`REPLICACION_Docker.md`](REPLICACION_Docker.md) para la guía completa
paso a paso (explicada para quien no sabe Docker) y troubleshooting.

### Opción 2: Local (sin Docker)

Si prefieres ejecutar sin Docker, necesitas instalar las dependencias
y compilar la extensión Cython manualmente.

**Requisitos:**
- Python 3.11+ (probado con 3.14)
- Compilador C: MSVC (Windows) o GCC (Linux)
- Dependencias: `pip install cython numpy jax codecarbon matplotlib`

```powershell
cd tarea_02_hpc

# 1. Descargar los 100M de decimales de Pi (100 MB)
python generate_pi.py

# 2. Compilar la extensión Cython
#    setup.py detecta el OS: usa /openmp (MSVC) o -fopenmp (GCC)
python setup.py build_ext --inplace

# 3. Ejecutar el benchmark
python main_benchmark_tarea2.py

# 4. (Opcional) Regenerar el PDF del artículo IEEE
python generar_pdf_ieee.py
```

Salida en `resultados/` (JSON, PNG, CSV).

> **Nota sobre Ray en local:** Ray no tiene wheels para Python 3.14
> (versión del autor). Si `import ray` falla, el código usa
> automáticamente `multiprocessing.Pool` + `SharedMemory` como fallback
> transparente con la misma semántica. En Python 3.11 o en Docker,
> Ray corre nativo.

### Opción 3: Regenerar solo los gráficos (sin re-correr el benchmark)

Si ya tienes `resultados/resultados.json` y solo quieres actualizar los
gráficos (por ejemplo, tras cambiar los títulos):

```python
# Los gráficos se generan dentro de main_benchmark_tarea2.py
# desde los datos en resultados.json. Re-ejecuta el script completo
# o usa las funciones plot_* directamente.
```

---

## Entorno experimental

- **CPU:** AMD Ryzen 5 8640HS (6 núcleos / 12 hilos, 3.5 GHz)
- **RAM:** 20 GB
- **OS:** Windows 11 (local) / Linux Debian (Docker)
- **Python:** 3.14.3 (local) / 3.11 (Docker)
- **OpenMP:** 4 threads
- **Ray:** 4 chunks (fallback multiprocessing+SharedMemory en Windows)
- **JAX:** backend CPU (sin GPU NVIDIA)
- **Energía:** codecarbon (estimación por TDP; AMD no soporta RAPL)

## Notas de implementación

- **`setup.py` multiplataforma:** detecta `sys.platform` y usa `/openmp`
  (MSVC, Windows) o `-fopenmp` (GCC, Linux). El mismo archivo compila
  en ambos entornos.
- **Ray fallback:** Ray no tiene wheels para Python 3.14. Si `import ray`
  falla, se sustituye por `multiprocessing.Pool` + `SharedMemory` con
  la misma semántica (zero-copy, Pool persistente). En Docker (Python 3.11)
  se usa Ray nativo.
- **JAX:** sin GPU NVIDIA disponible, corre en CPU. Se documenta como
  limitación en el paper.
- **Energía:** al ser CPU AMD + Windows, no se puede usar Intel RAPL.
  codecarbon estima el consumo a partir del TDP y la carga de CPU.
- **Docker multi-stage:** el `builder` tiene compiladores (~800 MB);
  el `runtime` solo `libgomp1` (~50 MB). Imagen final ligera.

## Referencias principales

- Horspool, *Practical Fast Searching in Strings*, SPE 1980
- Behnel et al., *Cython: The Best of Both Worlds*, IEEE CiSE 2011
- van der Walt et al., *The NumPy Array*, IEEE CiSE 2011
- Bradbury et al., *JAX*, 2018
- Moritz et al., *Ray: A Distributed Framework for Emerging AI Applications*, USENIX OSDI 2018
- Boettiger, *An Introduction to Docker for Reproducible Research*, ACM SIGOPS 2015
- Fischer, *Validating CodeCarbon Against External Measurements*, arXiv 2025

Ver [`referencias.bib`](referencias.bib) para la bibliografía completa (18 referencias).

## Licencia

MIT — Carlos Ojeda 2026