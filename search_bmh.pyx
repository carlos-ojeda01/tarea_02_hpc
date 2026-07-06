# cython: language_level=3
# cython: boundscheck=False
# cython: wraparound=False
# cython: initializedcheck=False
# cython: cdivision=True

from cython.parallel import prange
from libc.stdlib cimport malloc, free
import numpy as np
cimport numpy as cnp

cdef int bmh_c_search(const unsigned char* text, int text_len, const unsigned char* pattern, int pattern_len, int* shift_table) nogil:
    if pattern_len > text_len: return -1
    cdef int i = pattern_len - 1
    cdef int k
    while i < text_len:
        k = 0
        while k < pattern_len and text[i - k] == pattern[pattern_len - 1 - k]:
            k += 1
        if k == pattern_len: return i - pattern_len + 1
        i += shift_table[text[i]]
    return -1

def bmh_cython_sequential(bytes text_obj, bytes pattern_obj):
    cdef const unsigned char* text = text_obj
    cdef const unsigned char* pattern = pattern_obj
    cdef int text_len = len(text_obj)
    cdef int pattern_len = len(pattern_obj)
    cdef int shift_table[256]
    cdef int i
    for i in range(256): shift_table[i] = pattern_len
    for i in range(pattern_len - 1): shift_table[pattern[i]] = pattern_len - 1 - i
    return bmh_c_search(text, text_len, pattern, pattern_len, shift_table)

def bmh_cython_openmp(bytes text_obj, bytes pattern_obj, int num_threads=4):
    cdef const unsigned char* text = text_obj
    cdef const unsigned char* pattern = pattern_obj
    cdef int text_len = len(text_obj)
    cdef int pattern_len = len(pattern_obj)
    cdef int shift_table[256]
    cdef int idx
    for idx in range(256): shift_table[idx] = pattern_len
    for idx in range(pattern_len - 1): shift_table[pattern[idx]] = pattern_len - 1 - idx
    
    cdef int chunk_size = text_len // num_threads
    cdef int thread_id
    cdef int local_start
    cdef int local_end
    cdef int local_len
    cdef int local_match
    
    # Array de resultados por thread para evitar race conditions
    cdef int* results = <int*>malloc(num_threads * sizeof(int))
    if results == NULL:
        raise MemoryError("No se pudo asignar memoria para resultados de threads")
    
    for idx in range(num_threads):
        results[idx] = -1
    
    for thread_id in prange(num_threads, nogil=True, num_threads=num_threads):
        local_start = thread_id * chunk_size
        if thread_id == num_threads - 1:
            local_end = text_len
        else:
            local_end = (thread_id + 1) * chunk_size + pattern_len - 1
            if local_end > text_len: local_end = text_len
        local_len = local_end - local_start
        if local_len >= pattern_len:
            local_match = bmh_c_search(text + local_start, local_len, pattern, pattern_len, shift_table)
            if local_match != -1:
                results[thread_id] = local_start + local_match
    
    # Buscar el indice mas pequeno (primera ocurrencia)
    cdef int global_match_idx = -1
    for idx in range(num_threads):
        if results[idx] != -1:
            if global_match_idx == -1 or results[idx] < global_match_idx:
                global_match_idx = results[idx]
    
    free(results)
    return global_match_idx
