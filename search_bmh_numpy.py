"""Implementacion vectorizada del algoritmo Boyer-Moore-Horspool usando NumPy.

Estrategia
----------
En lugar de iterar digito a digito (como en la version Python pura),
construimos un arreglo de ventanas deslizantes de tamano m (longitud
del patron) y comparamos vectorialmente contra el patron.

Para evitar crear una matriz de n x m (que para 100M x 20 seria 2 GB),
procesamos por bloques:

  1. Tomamos un bloque del texto de tamano BLOCK.
  2. Generamos todas las ventanas del bloque con np.lib.stride_tricks.
  3. Comparamos con el patron en una sola operacion vectorizada.
  4. Si alguna ventana coincide, retornamos su posicion.

El uso de la tabla de saltos BMH original se pierde al vectorizar
(NumPy no permite skips condicionales vectoriales facilmente), por lo
que esta version es realmente un "sliding-window + comparacion
vectorizada" inspirado en BMH.  Esto se discute en el articulo.

Referencias
-----------
van der Walt et al., "The NumPy Array: A Structure for Efficient
Numerical Computation", IEEE CiSE 2011.
"""
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def bmh_numpy(text_bytes: bytes, pattern_bytes: bytes,
              block_size: int = 4_000_000) -> int:
    """Busqueda BMH-ish vectorizada con NumPy.

    Retorna el indice de la primera ocurrencia de pattern en text,
    o -1 si no se encuentra.
    """
    text_arr = np.frombuffer(text_bytes, dtype=np.uint8)
    pattern_arr = np.frombuffer(pattern_bytes, dtype=np.uint8)
    n = text_arr.shape[0]
    m = pattern_arr.shape[0]
    if m > n or m == 0:
        return -1

    # Patron revertido para comparacion coherente con sliding_window_view
    pattern_eq = pattern_arr  # solo comparacion de igualdad

    offset = 0
    while offset <= n - m:
        end = min(offset + block_size, n)
        block = text_arr[offset:end]

        # Ventanas deslizantes: shape (end-offset-m+1, m)
        windows = sliding_window_view(block, m)

        # Comparacion vectorizada: todas las ventanas a la vez
        matches = np.all(windows == pattern_eq, axis=1)

        local_idx = np.argmax(matches)
        if matches[local_idx]:
            return offset + int(local_idx)

        # Si no hubo match en este bloque, avanzamos
        # (descartamos los ultimos m-1 para no perder coincidencias
        # que crucen el limite del bloque)
        if end == n:
            return -1
        offset += block_size - (m - 1)

    return -1