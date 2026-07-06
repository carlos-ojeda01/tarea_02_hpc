# =============================================================================
# escenarios_docker.ps1 - Escenarios experimentales con Docker (Tarea 2 HPC)
#
# Replica manual, paso a paso, de los escenarios pedidos en trabajo.md:
#     "Escenarios Experimentales --> Ray, Docker (tar, image)"
#
# Cada seccion esta autocontenida y comenta el PORQUE de cada comando
# para que el lector pueda replicar manualmente sin este script.
#
# Requisitos:
#   - Docker Desktop instalado y corriendo (WSL2 backend).
#   - Estar en la carpeta tarea_02/ (donde esta el Dockerfile).
# =============================================================================

# -----------------------------------------------------------------------------
# 0) Verificacion previa
# -----------------------------------------------------------------------------
docker --version
docker info --format '{{.OperatingSystem}}'   # deberia decir Docker Desktop

# -----------------------------------------------------------------------------
# 1) Construir la imagen desde el Dockerfile
#    "docker build" lee el Dockerfile, ejecuta cada instruccion en una capa
#    y produce una imagen local etiquetada 'hpc-tarea2-bmh:latest'.
# -----------------------------------------------------------------------------
docker build -t hpc-tarea2-bmh:latest .

# Ver las imagenes locales
docker images

# -----------------------------------------------------------------------------
# 2) Escenario IMAGE: ejecutar el benchmark dentro del contenedor
#    docker run crea un contenedor a partir de la imagen y ejecuta el CMD.
#    -v monta ./resultados del host en /app/resultados del contenedor.
#    --rm borra el contenedor al terminar (no acumula contenedores parados).
#    --cpus=4 limita a 4 nucleos (configuracion del paper).
# -----------------------------------------------------------------------------
docker run --rm --name hpc-tarea2-run -v ${PWD}/resultados:/app/resultados --cpus=4 hpc-tarea2-bmh:latest

# Inspeccionar la imagen (metadata OCI, capas, tamano)
docker image inspect hpc-tarea2-bmh:latest --format '{{json .Config.Cmd}}'

# -----------------------------------------------------------------------------
# 3) Escenario TAR: empaquetar el contenedor en un tarball
#    "docker build -o type=tar,dest=imagen.tar ." produce un tar con todo
#    el contenido del sistema de archivos de la imagen (sin metadata Docker).
#    Util para inspeccionar el contenido sin importar la imagen.
# -----------------------------------------------------------------------------
docker build -o type=tar,dest=hpc-tarea2-bmh.tar .

# Listar el contenido del tar (veras /usr, /app, ... )
tar -tf hpc-tarea2-bmh.tar | head -50

# Tamaño del tarball
ls -lh hpc-tarea2-bmh.tar

# -----------------------------------------------------------------------------
# 4) Escenario SAVE/LOAD: exportar la imagen Docker a un archivo portable
#    "docker save" serializa la imagen + todas sus capas + metadata a un
#    tarball portable.  Se puede copiar a otra maquina y cargar con
#    "docker load" sin necesidad de un registry.
#    Diferencia con el tar del paso 3: save conserva las capas Docker y el
#    manifesto, por lo que la imagen se puede correr directamente tras load.
# -----------------------------------------------------------------------------
docker save -o hpc-tarea2-bmh-image.tar hpc-tarea2-bmh:latest

ls -lh hpc-tarea2-bmh-image.tar

# Simular migracion a otra maquina: borramos la imagen local y la
# restauramos desde el tarball (usando --force por si quedan referencias).
docker rmi hpc-tarea2-bmh:latest
docker load -i hpc-tarea2-bmh-image.tar

# Verificar que la imagen se restauró
docker images | findstr hpc-tarea2-bmh

# Volver a ejecutar el benchmark desde la imagen cargada (verificacion)
docker run --rm --name hpc-tarea2-verify -v ${PWD}/resultados:/app/resultados --cpus=4 hpc-tarea2-bmh:latest

# -----------------------------------------------------------------------------
# 5) Escenario RAY dentro de Docker (Ray nativo, no multiprocessing)
#    En el contenedor Linux con Python 3.11 si hay wheel de Ray, por lo que
#    search_bmh_ray.backend_name() devuelve "ray" (no "multiprocessing").
#    Para evidencia, entramos al contenedor y preguntamos el backend:
# -----------------------------------------------------------------------------
docker run --rm hpc-tarea2-bmh:latest python -c "import search_bmh_ray; print('Backend:', search_bmh_ray.backend_name())"

# -----------------------------------------------------------------------------
# 6) docker-compose (alternativa al docker run del paso 2)
# -----------------------------------------------------------------------------
docker compose up --build

# -----------------------------------------------------------------------------
# 7) Limpieza (opcional)
# -----------------------------------------------------------------------------
# docker rmi hpc-tarea2-bmh:latest
# Remove-Item hpc-tarea2-bmh.tar, hpc-tarea2-bmh-image.tar