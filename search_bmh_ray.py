"""Implementacion paralela del algoritmo Boyer-Moore-Horspool usando Ray.

Estrategia
----------
Ray permite paralelismo de tareas distribuido (multi-nodo o
multi-proceso en un solo nodo).  Para la busqueda BMH dividimos el
texto en N chunks (uno por nucleo logico) y lanzamos un task Ray por
chunk que ejecuta la version Cython secuencial sobre su porcion.

Cada chunk se solapa con el siguiente en (m-1) digitos para no perder
coincidencias que crucen el limite.  El resultado global es el indice
mas pequeno entre todos los matches encontrados.

Optimizacion clave (evita el bottleneck de IPC)
------------------------------------------------
El problema principal al paralelizar sobre un texto de 100 MB en
Python es el costo de pasar los datos a cada worker:

  * Implementacion naif: pasar los 100 MB completos a cada worker y
    hacer el slice dentro -> 4 x 100 = 400 MB de pickle + IPC.
  * Slice en el padre:   pasar solo el chunk de 25 MB a cada worker
    -> 4 x 25 = 100 MB de pickle + IPC.  Mejor pero sigue dominando.
  * Memoria compartida:  colocar el texto en una region SharedMemory
    una sola vez; cada worker la mapea sin copia (zero-copy).  El
    overhead de IPC se reduce a los metadatos (handle, offset,
    longitud).  Esto es lo que hace esta implementacion.

Con Ray nativo el efecto equivalente se logra con `ray.put`, que
deposita el texto en el *object store* (memoria compartida con mmap);
cada task recibe un ObjectRef, no una copia.

Patron inspirado en el taller de Luis Veas (Clase 1 HPC):
  @ray.remote(num_cpus=1)
  def tarea(n): ...
  futuros = [tarea.remote(n) for _ in range(N)]
  resultados = ray.get(futuros)

La diferencia con Montecarlo es que aqui las tareas comparten un
texto grande, por lo que usamos ray.put / SharedMemory para evitar
re-enviar los 100 MB a cada worker.

Fallback multiprocessing + SharedMemory
---------------------------------------
Ray aun no publica wheels para CPython 3.14 (usado en la maquina
Windows del autor).  Si `import ray` falla, se sustituye por
`multiprocessing.Pool` + `multiprocessing.shared_memory.SharedMemory`
con la misma semantica zero-copy.  Dentro del contenedor Docker Linux
(Python 3.11) si se usa Ray nativo con object store.

Referencias
-----------
Moritz et al., "Ray: A Distributed Framework for Emerging AI
Applications", USENIX OSDI 2018.
"""
from multiprocessing import Pool

try:
    import ray
    _HAVE_RAY = True
except Exception:
    ray = None
    _HAVE_RAY = False

# Pool persistente (lazy init) para evitar pagar el overhead de spawn
# en cada llamada.  En Windows, `spawn` re-importa el interprete +
# librerias + search_bmh por worker (~600 ms cada uno); con un Pool
# persistente ese costo se paga una sola vez en la primera llamada y
# las siguientes reutilizan los workers.
_PERSISTENT_POOL = None
_PERSISTENT_POOL_SIZE = None


def _get_pool(num_procs):
    """Devuelve un Pool persistente reutilizable entre llamadas."""
    global _PERSISTENT_POOL, _PERSISTENT_POOL_SIZE
    if _PERSISTENT_POOL is None or _PERSISTENT_POOL_SIZE != num_procs:
        if _PERSISTENT_POOL is not None:
            _PERSISTENT_POOL.terminate()
        _PERSISTENT_POOL = Pool(processes=num_procs)
        _PERSISTENT_POOL_SIZE = num_procs
    return _PERSISTENT_POOL


# ---------------------------------------------------------------------------
# Worker multiprocessing con SharedMemory (zero-copy)
# ---------------------------------------------------------------------------
def _mp_worker_shm(args):
    """Worker que lee su chunk desde SharedMemory (zero-copy pickle).

    Lee del mmap subyacente con slicing (devuelve bytes, no memoryview),
    evitando el bug "cannot close exported pointers exist".

    args = (shm_name, text_len, pattern_bytes, start, end)
    """
    shm_name, text_len, pattern_bytes, start, end = args
    from multiprocessing.shared_memory import SharedMemory
    shm = SharedMemory(name=shm_name)
    try:
        # shm._mmap[start:end] devuelve bytes directamente (sin view)
        chunk = shm._mmap[start:end]
    finally:
        shm.close()
    import search_bmh
    local = search_bmh.bmh_cython_sequential(chunk, pattern_bytes)
    if local == -1:
        return -1
    return start + local


# ---------------------------------------------------------------------------
# Worker Ray (object store zero-copy)
# ---------------------------------------------------------------------------
if _HAVE_RAY:
    @ray.remote(num_cpus=1)
    def _ray_worker(chunk, pattern_bytes, start):
        """Ray: chunk viene del object store (zero-copy via mmap)."""
        import search_bmh
        local = search_bmh.bmh_cython_sequential(chunk, pattern_bytes)
        if local == -1:
            return -1
        return start + local


# ---------------------------------------------------------------------------
# Orquestador
# ---------------------------------------------------------------------------
def _chunk_bounds(n, m, num_chunks):
    """Devuelve lista de (start, end) para los num_chunks solapados."""
    chunk_size = n // num_chunks
    bounds = []
    for i in range(num_chunks):
        start = i * chunk_size
        if i == num_chunks - 1:
            end = n
        else:
            end = (i + 1) * chunk_size + (m - 1)
            if end > n:
                end = n
        bounds.append((start, end))
    return bounds


def bmh_ray(text_bytes, pattern_bytes, num_chunks=4):
    """Busqueda BMH paralela (Ray con object store o multiprocessing+SHM).

    El texto se coloca una sola vez en memoria compartida (Ray object
    store o SharedMemory) y cada worker mapea su porcion sin copia
    pickle.  El overhead de IPC se reduce de O(n) a O(1) por worker.
    """
    n = len(text_bytes)
    m = len(pattern_bytes)
    if m > n or m == 0:
        return -1

    bounds = _chunk_bounds(n, m, num_chunks)

    if _HAVE_RAY:
        # Patron de Luis Veas: ray.shutdown() + ray.init()
        ray.shutdown()
        ray.init(ignore_reinit_error=True, log_to_driver=False)
        # Depositamos el texto una sola vez en el object store.
        text_ref = ray.put(text_bytes)
        pattern_ref = ray.put(pattern_bytes)
        # Cada task recibe el ObjectRef (zero-copy) + su offset.
        refs = [_ray_worker.remote(text_ref, pattern_ref, start)
                for start, end in bounds]
        results = ray.get(refs)
    else:
        # ---- multiprocessing + SharedMemory (zero-copy en Windows) ----
        from multiprocessing.shared_memory import SharedMemory
        shm = SharedMemory(create=True, size=n)
        try:
            # Escribir via mmap subyacente (no crea memoryview exportado).
            # mmap.__setitem__ con bytes funciona y no deja pointers.
            shm._mmap.seek(0)
            shm._mmap.write(text_bytes)
            args = [(shm.name, n, pattern_bytes, start, end)
                    for start, end in bounds]
            pool = _get_pool(num_chunks)
            results = pool.map(_mp_worker_shm, args)
        finally:
            shm.close()
            shm.unlink()

    matches = [r for r in results if r != -1]
    if not matches:
        return -1
    return min(matches)


def backend_name():
    return "ray" if _HAVE_RAY else "multiprocessing+SHM"