# Guia de empaquetamiento Docker — Tarea 2 HPC

> Esta guia esta escrita para alguien que **no sabe nada de Docker**.
> Cada comando se explica paso a paso y se indica el PORQUE, de modo
> que podrias replicar manualmente todo el proceso sin esta guia.

---

## 0) Que es Docker y para que lo usamos aqui

**Docker** es una herramienta que empaqueta una aplicacion junto con
*todas sus dependencias* (librerias de sistema, versiones de Python,
compilador, etc.) en una **imagen** inmutable.  A partir de una
imagen se instancian **contenedores** que se ejecutan de forma
aislada pero comparten el kernel del host.

**Por que lo necesitamos en esta tarea:**

1. **Reproducibilidad:** la extension Cython compilada para Windows
   (`search_bmh.cp314-win_amd64.pyd`) **no funciona en Linux** ni en
   otra version de Python.  Docker nos permite entregar una imagen
   Linux con la extension ya compilada, lista para correr en
   cualquier maquina.

2. **OpenMP multiplataforma:** en Windows compilamos con MSVC
   (`/openmp`); en Linux con GCC (`-fopenmp`).  El `setup.py` que
   escribimos detecta la plataforma y usa el flag correcto, pero el
   contenedor Linux garantiza que GCC + `libgomp1` esten presentes.

3. **Ray nativo:** Ray no tiene wheels para Python 3.14 (la version
   de la maquina del autor), por lo que localmente usamos
   `multiprocessing` como fallback.  Dentro del contenedor (Python
   3.11) si podemos usar Ray real.

4. **Medicion de energia consistente:** codecarbon estima el consumo
   a partir del TDP del CPU y la carga.  Correr dentro del contenedor
   con `--cpus=4` fija el numero de vCPUs y hace la medicion
   comparable entre corridas.

> Referencia academica: Boettiger, *An Introduction to Docker for
> Reproducible Research*, ACM SIGOPS OSR 2015 [Boettiger2015].

---

## 1) Requisitos previos

- **Windows 10/11** con **WSL2** instalado:
  ```powershell
  wsl --install
  # Reinicia el equipo cuando lo pida
  ```
- **Docker Desktop** instalado desde <https://www.docker.com/products/docker-desktop>.
  Tras instalarlo, abre Docker Desktop y verifica:
  ```powershell
  docker --version          # Docker version 24+ OK
  docker info               # Server Version ... Operating System: Docker Desktop
  ```

---

## 2) Anatomia de los artefactos Docker entregados

```
tarea_02/
├── Dockerfile              # Receta para construir la imagen
├── docker-compose.yml      # Orquestacion (build + run + volumes)
├── .dockerignore           # Que excluir del contexto de build
├── requirements.txt        # Dependencias Python del contenedor
├── escenarios_docker.ps1   # Script con todos los escenarios (tar/image/save/load)
└── README_Docker.md        # Esta guia
```

### 2.1 Dockerfile (explicado linea por linea)

```dockerfile
FROM python:3.11-slim AS builder        # (1) Imagen base
RUN apt-get update && apt-get install -y \
        build-essential gcc g++ libgomp1 ...   # (2) Compiladores + OpenMP
COPY requirements.txt .
RUN pip install -r requirements.txt     # (3) Dependencias Python
COPY search_bmh.pyx setup.py ./
RUN python setup.py build_ext --inplace # (4) Compila Cython con -fopenmp
COPY generate_pi.py ./
RUN python generate_pi.py               # (5) Descarga 100M de Pi en build

FROM python:3.11-slim AS runtime        # (6) Stage runtime ligero
RUN apt-get install -y libgomp1         # (7) Solo runtime OpenMP
COPY --from=builder .../site-packages ...  # (8) Copia dependencias
COPY --from=builder /build/search_bmh*.so ./  # (9) Extension compilada
COPY --from=builder /build/pi_100m.txt ./     # (10) Dataset
VOLUME ["/app/resultados"]              # (11) Carpeta de salida
CMD ["python", "main_benchmark_tarea2.py"]    # (12) Comando por defecto
```

**Puntos clave:**
- **Multi-stage:** el `builder` tiene compiladores (~800 MB); el
  `runtime` solo necesita `libgomp1` (~50 MB).  Imagen final mas
  ligera.
- **`libgomp1`:** libreria runtime de OpenMP para GCC.  Sin ella,
  `bmh_cython_openmp` falla al cargar el `.so`.
- **`setup.py` multiplataforma:** detecta `sys.platform` y usa
  `/openmp` (Windows) o `-fopenmp` (Linux).  El mismo archivo sirve
  en ambas.

### 2.2 setup.py multiplataforma (extracto)

```python
if sys.platform == "win32":
    compile_args = ["/openmp"]        # MSVC
    link_args = []
else:
    compile_args = ["-fopenmp", "-O3"]  # GCC
    link_args = ["-fopenmp"]
```

---

## 3) Replicacion manual, paso a paso

### 3.1 Construir la imagen

```powershell
cd tarea_02
docker build -t hpc-tarea2-bmh:latest .
```

**Que pasa aqui:**
- Docker lee el `Dockerfile`, ejecuta cada instruccion en una capa
  cacheable, y produce una imagen local etiquetada
  `hpc-tarea2-bmh:latest`.
- El `.` final es el **build context**: la carpeta actual.  Todo lo
  que no este en `.dockerignore` se envia al daemon Docker.

Verifica que la imagen existe:
```powershell
docker images
# REPOSITORY          TAG       IMAGE ID        CREATED         SIZE
# hpc-tarea2-bmh      latest    abc123...       1 min ago       450MB
```

### 3.2 Escenario IMAGE: ejecutar el benchmark en el contenedor

```powershell
docker run --rm --name hpc-tarea2-run `
  -v ${PWD}/resultados:/app/resultados `
  --cpus=4 `
  hpc-tarea2-bmh:latest
```

**Que pasa aqui:**
- `docker run` crea un contenedor a partir de la imagen.
- `--rm` lo borra al terminar (no acumula contenedores).
- `-v ${PWD}/resultados:/app/resultados` **monta** la carpeta
  `resultados/` del host dentro de `/app/resultados` del contenedor.
  Todo lo que el benchmark escriba ahi aparece en tu disco.
- `--cpus=4` limita el contenedor a 4 vCPUs (configuracion del paper:
  `num_threads=4`, `num_chunks=4`).
- Al final, sin argumento extra, se ejecuta el `CMD` del Dockerfile:
  `python main_benchmark_tarea2.py`.

Salida esperada en `./resultados/`:
```
resultados/
├── resultados.json
├── t2_tiempo_A.png  t2_tiempo_B.png
├── t2_energia_A.png t2_energia_B.png t2_energia_combined.png
├── t2_speedup_A.png t2_speedup_B.png t2_speedup_combined.png
└── emissions_*.csv  (uno por tecnica)
```

### 3.3 Escenario TAR: empaquetar el sistema de archivos en tarball

```powershell
docker build -o type=tar,dest=hpc-tarea2-bmh.tar .
```

**Que pasa aqui:**
- `docker build -o type=tar,dest=...` construye la imagen pero en
  lugar de registrarla en el daemon, vuelca **todo el sistema de
  archivos** de la ultima etapa a un tarball.
- Es util para auditar el contenido de la imagen sin importarla.

Inspecciona el contenido:
```powershell
tar -tf hpc-tarea2-bmh.tar | Select-Object -First 30
# Veras /usr/bin/python3.11, /app/search_bmh.cpython-311-x86_64-linux-gnu.so, etc.
```

### 3.4 Escenario SAVE/LOAD: imagen Docker portable

```powershell
# Exporta la imagen + todas sus capas + manifesto a un tarball
docker save -o hpc-tarea2-bmh-image.tar hpc-tarea2-bmh:latest

# Simula migracion a otra maquina: borra la imagen local
docker rmi hpc-tarea2-bmh:latest

# Restaura la imagen desde el tarball
docker load -i hpc-tarea2-bmh-image.tar

# Verifica
docker images | findstr hpc-tarea2-bmh
# hpc-tarea2-bmh   latest   abc123...   1 min ago   450MB

# Corre el benchmark desde la imagen restaurada
docker run --rm -v ${PWD}/resultados:/app/resultados --cpus=4 hpc-tarea2-bmh:latest
```

**Diferencia clave TAR vs SAVE:**
| | `docker build -o type=tar` | `docker save` |
|---|---|---|
| Contenido | Sistema de archivos plano | Imagen + capas + manifesto Docker |
| Portable | Inspeccionable, no corrible | Corrible tras `docker load` |
| Uso tipico | Auditoria, debugging | Migracion, distribucion sin registry |

### 3.5 Escenario RAY nativo dentro de Docker

Dentro del contenedor (Python 3.11 + Linux) Ray tiene wheels, por lo
que `search_bmh_ray.backend_name()` devuelve `"ray"` (no
`"multiprocessing"` como en Windows).

```powershell
docker run --rm hpc-tarea2-bmh:latest python -c "import search_bmh_ray; print(search_bmh_ray.backend_name())"
# ray
```

### 3.6 docker-compose (alternativa orquestada)

```powershell
docker compose up --build
```

`docker-compose.yml` declara el build, el volume, los limites de CPU
y memoria.  Equivalente al `docker run` del paso 3.2 pero
reproducible y versionado.

---

## 4) Buenas y malas practicas aplicadas

| Buena practica | Donde | Malas practicas evitadas |
|---|---|---|
| Multi-stage build | `Dockerfile` | Imagen final con compiladores innecesarios |
| `.dockerignore` | raiz | Enviar `pi_100m.txt` (100 MB) al contexto cada build |
| Capa de dependencias antes que codigo | `COPY requirements.txt` + `pip install` antes de `COPY *.py` | Reinstalar Ray/JAX en cada cambio de codigo |
| `libgomp1` en runtime | Stage 2 | `bmh_cython_openmp` falla al cargar el .so |
| `VOLUME` para resultados | `Dockerfile` | Perder resultados al destruir el contenedor |
| `--cpus=4` | `docker run` / `compose` | Resultados no comparables por usar distinto nº cores |
| `MPLBACKEND=Agg` | `Dockerfile` env | matplotlib intenta abrir display inexistente |
| `python:3.11-slim` | base | Imagen full con herramientas innecesarias |

---

## 5) Comandos rapidos de referencia

```powershell
# Construir
docker build -t hpc-tarea2-bmh:latest .

# Correr
docker run --rm -v ${PWD}/resultados:/app/resultados --cpus=4 hpc-tarea2-bmh:latest

# Listar imagenes
docker images

# Listar contenedores (corriendo y parados)
docker ps -a

# Ver capas de una imagen (capas, tamano, comandos)
docker history hpc-tarea2-bmh:latest

# Entrar al contenedor interactivo
docker run --rm -it --entrypoint bash hpc-tarea2-bmh:latest

# Exportar imagen
docker save -o img.tar hpc-tarea2-bmh:latest

# Importar imagen
docker load -i img.tar

# Borrar imagen
docker rmi hpc-tarea2-bmh:latest

# Borrar todos los contenedores parados
docker container prune

# Borrar imagenes sin etiquetar (dangling)
docker image prune
```

---

## 6) Troubleshooting

**`docker: command not found`**
→ Docker Desktop no esta corriendo.  Abrelo desde el menu Inicio.

**`bmh_cython_openmp` falla con `undefined symbol: GOMP_parallel`**
→ Falta `libgomp1` en el stage runtime.  Verifica la linea
`RUN apt-get install -y libgomp1` en el Dockerfile.

**`Cannot connect to the Docker daemon`**
→ En Windows, abre Docker Desktop y espera a que diga "Engine running".

**El benchmark no escribe en `./resultados/`**
→ El bind mount falla.  En Windows con WSL2, usa rutas absolutas
estilo `C:\Users\carlo\...\tarea_02\resultados` o `${PWD}`.

**`ray.init()` falla dentro del contenedor**
→ Ray necesita `/dev/shm` mas grande.  Anade `--shm-size=1g` al
`docker run`, o en compose: `shm_size: 1g`.