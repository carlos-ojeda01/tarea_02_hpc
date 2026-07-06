"""setup.py multiplataforma para compilar search_bmh.pyx.

Windows (MSVC):  usa /openmp
Linux  (GCC):    usa -fopenmp tanto al compilar como al enlazar

Detecta plataforma automaticamente, por lo que el mismo archivo sirve
para construir la extension Cython+OpenMP en la maquina Windows del
autor y dentro del contenedor Docker Linux sin cambios.
"""
import sys
from setuptools import setup
from setuptools.extension import Extension
from Cython.Build import cythonize
import numpy as np

if sys.platform == "win32":
    compile_args = ["/openmp"]
    link_args = []
else:
    compile_args = ["-fopenmp", "-O3"]
    link_args = ["-fopenmp"]

ext_modules = [
    Extension(
        "search_bmh",
        ["search_bmh.pyx"],
        extra_compile_args=compile_args,
        extra_link_args=link_args,
        include_dirs=[np.get_include()],
    )
]

setup(name="BMH_HPC", ext_modules=cythonize(ext_modules, language_level=3))