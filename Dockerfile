# =============================================================================
# Dockerfile - Benchmark HPC Tarea 2: Boyer-Moore-Horspool (5 técnicas)
#
# Imagen base: python:3.11-slim (Linux, GCC)
#   - Compila la extension Cython con -fopenmp (GCC)
#   - Instala NumPy, JAX (CPU), Ray, codecarbon, matplotlib
#   - Descarga 100M de decimales de Pi en build time (cacheable)
#   - Ejecuta el benchmark main_benchmark_tarea2.py al correr el contenedor
#
# Multi-stage:
#   builder  -> compila search_bmh.pyx a search_bmh*.so (no portable a Windows)
#   runtime  -> imagen final ligera con solo lo necesario para ejecutar
#
# Referencias:
#   - Boettiger, "An Introduction to Docker for Reproducible Research",
#     ACM SIGOPS OSR 2015.
# =============================================================================

# ---- Stage 1: builder ----
FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Compiladores y libgomp (runtime OpenMP de GCC)
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        gcc \
        g++ \
        libgomp1 \
        wget \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /build

# Instalar dependencias primero (cache de capas)
COPY requirements.txt .
RUN pip install -r requirements.txt

# Copiar codigo fuente y compilar la extension Cython
COPY search_bmh.pyx setup.py ./
RUN python setup.py build_ext --inplace

# Descargar 100M de decimales de Pi en build time (cacheable)
COPY generate_pi.py ./
RUN python generate_pi.py

# ---- Stage 2: runtime ----
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    MPLBACKEND=Agg

# Solo libgomp1 en runtime para OpenMP
RUN apt-get update && apt-get install -y --no-install-recommends \
        libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copiar dependencias instaladas del builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copiar codigo fuente y la extension compilada (.so Linux)
COPY search_bmh.pyx search_bmh_numpy.py search_bmh_jax.py search_bmh_ray.py ./
COPY main_benchmark_tarea2.py setup.py ./
COPY --from=builder /build/search_bmh*.so ./

# Copiar el dataset de Pi (100M)
COPY --from=builder /build/pi_100m.txt ./

# Carpeta de resultados (volumen montado en runtime)
RUN mkdir -p /app/resultados
VOLUME ["/app/resultados"]

# Metadata OCI
LABEL org.opencontainers.image.title="HPC-Tarea2-BMH" \
      org.opencontainers.image.description="Benchmark Boyer-Moore-Horspool: Python/NumPy/Cython/OpenMP/JAX/Ray con codecarbon" \
      org.opencontainers.image.author="Carlos Ojeda" \
      org.opencontainers.image.licenses="MIT"

# Por defecto: ejecutar el benchmark completo
CMD ["python", "main_benchmark_tarea2.py"]