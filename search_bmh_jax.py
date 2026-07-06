"""Implementacion vectorizada del algoritmo Boyer-Moore-Horspool usando JAX.

Estrategia
----------
JAX no maneja strings nativamente; al igual que NumPy convertimos el
texto a un arreglo jnp.uint8 y hacemos una busqueda por ventanas
deslizantes vectorizada.

El enfoque mas JIT-friendly en JAX para comparar ventanas contra un
patron es la CORRELACION: calculamos la suma de coincidencias
digito a digito entre el patron y cada ventana deslizando el patron
como un kernel de convolucion 1D.  Las posiciones donde la suma
== m (longitud del patron) son matches.

Para reducir el overhead de recompilacion, compilamos la funcion de
correlacion por bloque una sola vez con @jax.jit y la reutilizamos.

El backend por defecto en esta maquina es CPU (sin GPU NVIDIA).
Esto se documenta en el articulo como una limitacion del entorno
experimental: JAX brilla en GPU/TPU, y su overhead de despacho sobre
CPU puede hacer que sea mas lento que NumPy para tareas no batched.
Sin embargo, el ejercicio sigue siendo valido como comparacion de
modelos de programacion (vectorizacion + JIT vs. C pragmatism).

Referencias
-----------
Bradbury et al., "JAX: Composable Transformations of Python+NumPy
Programs", 2018.
"""
import numpy as np
import jax
import jax.numpy as jnp


@jax.jit(static_argnums=(2,))
def _match_block(block: jnp.ndarray, pattern: jnp.ndarray,
                 m: int) -> jnp.ndarray:
    """Devuelve arreglo booleano: True donde starts un match.

    Usa correlacion 1D: para cada posicion i del bloque,
    cuenta cuantos digitos coinciden entre block[i:i+m] y pattern.
    Las posiciones con coincidencias == m son matches.
    """
    # Comparacion vectorizada via vmap sobre posiciones iniciales,
    # pero usando jnp.equal + reduce (no slicing dinamico).
    n = block.shape[0]
    starts = jnp.arange(n - m + 1)

    def count_eq(s):
        # Comparacion elemento a elemento sin slice dinamico:
        # usamos take con indices absolutos.
        idx = s + jnp.arange(m)
        window = block[idx]
        return jnp.sum(window == pattern)

    counts = jax.vmap(count_eq)(starts)
    return counts == m


def bmh_jax(text_bytes: bytes, pattern_bytes: bytes,
            block_size: int = 2_000_000) -> int:
    """Busqueda BMH-ish vectorizada con JAX (backend CPU por defecto).

    Retorna el indice de la primera ocurrencia o -1.
    """
    text_np = np.frombuffer(text_bytes, dtype=np.uint8)
    pattern_np = np.frombuffer(pattern_bytes, dtype=np.uint8)
    n = text_np.shape[0]
    m = pattern_np.shape[0]
    if m > n or m == 0:
        return -1

    pattern_j = jnp.asarray(pattern_np)

    offset = 0
    while offset <= n - m:
        end = min(offset + block_size, n)
        block_j = jnp.asarray(text_np[offset:end])
        matches = _match_block(block_j, pattern_j, m)
        matches_np = np.asarray(matches)
        local_idx = int(np.argmax(matches_np))
        if matches_np[local_idx]:
            return offset + local_idx
        if end == n:
            return -1
        offset += block_size - (m - 1)

    return -1


def jax_backend() -> str:
    """Devuelve el backend activo de JAX (cpu / gpu / tpu)."""
    return jax.default_backend()