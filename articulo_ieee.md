---
title: "Evaluación Comparativa de Técnicas de Alto Rendimiento para la Búsqueda de Patrones en Decimales de Pi: Python, NumPy, Cython, OpenMP, JAX y Ray"
abstract: "Este trabajo evalúa cinco enfoques de computación de alto rendimiento (HPC) para la búsqueda exacta de patrones sobre 100 millones de decimales de π mediante el algoritmo Boyer-Moore-Horspool (BMH). Se comparan una línea base interpretada en Python, una versión vectorizada con NumPy, una implementación compilada con Cython en sus variantes secuencial y paralela con OpenMP, una versión vectorizada y JIT-compilada con JAX, y una versión paralela distribuida con Ray (con fallback a multiprocessing+SharedMemory en Windows). Para cada técnica se miden el tiempo de ejecución y el consumo energético estimado mediante codecarbon, en dos escenarios: patrón encontrado en una posición conocida y patrón inexistente (peor caso). Los resultados muestran que Cython+OpenMP alcanza el mayor speedup (49×–106×) y el menor consumo energético, seguido por Ray/multiprocessing con 6×–12× gracias al uso de memoria compartida para evitar el overhead de IPC. Las técnicas vectorizadas (NumPy, JAX) sufren overhead en CPU para esta carga de trabajo de búsqueda de cadenas. Adicionalmente, se empaqueta toda la aplicación en un contenedor Docker multiplataforma para garantizar la reproducibilidad, documentando los escenarios experimentales de imagen, tarball y save/load."
keywords: "Boyer-Moore-Horspool, HPC, Cython, OpenMP, JAX, Ray, codecarbon, Docker, búsqueda de patrones, eficiencia energética"
author: "Carlos Ojeda"
affiliation: "Magíster en Informática — Computación de Alto Rendimiento (HPC)"
date: "Julio 2026"
---

# Evaluación Comparativa de Técnicas de Alto Rendimiento para la Búsqueda de Patrones en Decimales de Pi

## Python, NumPy, Cython, OpenMP, JAX y Ray

**Carlos Ojeda**
Magíster en Informática — Computación de Alto Rendimiento (HPC)
Julio 2026

**Repositorio:** https://github.com/carlos-ojeda01/tarea_02_hpc

---

## Resumen

Este trabajo evalúa cinco enfoques de computación de alto rendimiento (HPC) para la búsqueda exacta de patrones sobre 100 millones de decimales de π mediante el algoritmo Boyer-Moore-Horspool (BMH). Se comparan una línea base interpretada en Python, una versión vectorizada con NumPy, una implementación compilada con Cython en sus variantes secuencial y paralela con OpenMP, una versión vectorizada y JIT-compilada con JAX, y una versión paralela distribuida con Ray (con fallback a multiprocessing+SharedMemory en Windows). Para cada técnica se miden el tiempo de ejecución y el consumo energético estimado mediante codecarbon, en dos escenarios: patrón encontrado en una posición conocida y patrón inexistente (peor caso). Los resultados muestran que Cython+OpenMP alcanza el mayor speedup (49×–106×) y el menor consumo energético, seguido por Ray/multiprocessing con 6×–12× gracias al uso de memoria compartida para evitar el overhead de IPC. Las técnicas vectorizadas (NumPy, JAX) sufren overhead en CPU para esta carga de trabajo de búsqueda de cadenas. Adicionalmente, se empaqueta toda la aplicación en un contenedor Docker multiplataforma para garantizar la reproducibilidad, documentando los escenarios experimentales de imagen, tarball y save/load.

**Palabras clave** — Boyer-Moore-Horspool, HPC, Cython, OpenMP, JAX, Ray, codecarbon, Docker, búsqueda de patrones, eficiencia energética.

---

## I. Introducción

La búsqueda exacta de patrones en cadenas de texto es una operación fundamental en bioinformática, minería de datos, seguridad de redes y procesamiento de logs a escala. Cuando el texto de entrada alcanza tamaños del orden de $10^8$ caracteres o más, la elección de la técnica de implementación tiene un impacto decisivo no solo en el tiempo de ejecución sino también en el consumo energético del hardware, un aspecto cada vez más relevante en el contexto de la computación verde y la eficiencia en HPC [Patel2019].

El algoritmo **Boyer-Moore-Horspool (BMH)** [Horspool1980] es una de las heurísticas más populares para la búsqueda exacta de un patrón dentro de un texto, debido a su simplicidad y buen comportamiento promedio sublineal. Su núcleo consiste en comparar el patrón de derecha a izquierda contra ventanas del texto y desplazar el patrón según una tabla de saltos precomputada a partir del último carácter de cada ventana.

Python es el lenguaje más utilizado en ciencia de datos y computación científica, pero su naturaleza interpretada lo hace orders of magnitude más lento que C para cargas CPU-bound. Esto ha motivado un ecosistema de herramientas que aceleran Python: Cython [Behnel2011] permite añadir tipado estático y compilar a C; NumPy [vanderWalt2011] vectoriza operaciones sobre arreglos; JAX [Bradbury2018] aporta diferenciación automática y compilación JIT sobre aceleradores; y Ray [Moritz2018] ofrece paralelismo de tareas distribuido. Sin embargo, cada técnica tiene un costo de overhead y un dominio de aplicabilidad distintos, por lo que es necesario evaluarlas empíricamente sobre una carga de trabajo representativa.

Este artículo extiende un trabajo previo (Tarea 1) que comparaba únicamente Python, Cython secuencial y Cython+OpenMP. Las contribuciones de este trabajo son:

1. **Ampliar el benchmark a cinco técnicas** (Python, NumPy, Cython, Cython+OpenMP, JAX y Ray) sobre el mismo dataset y algoritmo.
2. **Incorporar métricas de consumo energético** mediante codecarbon para evaluar no solo rendimiento sino también eficiencia.
3. **Empaquetar la aplicación en Docker** (multi-stage, multiplataforma) con escenarios de imagen, tarball y save/load para garantizar reproducibilidad.
4. **Discutir las limitaciones** de aplicar técnicas vectorizadas (NumPy, JAX) a un problema de búsqueda de cadenas, y de usar Ray en un solo nodo.

El resto del artículo se organiza así: la Sección II revisa trabajos relacionados; la Sección III describe la solución propuesta (metodología y escenarios experimentales); la Sección IV presenta los resultados; la Sección V discute las limitaciones y hallazgos; y la Sección VI concluye.

---

## II. Trabajos Relacionados

### A. Búsqueda de patrones y BMH

El algoritmo BMH fue introducido por Horspool [Horspool1980] como una simplificación de Boyer-Moore que retaine la heurística de tabla de saltos pero con menor overhead. Mahmoud et al. [Mahmoud1997] analizaron su comportamiento probabilístico, estableciendo el caso promedio sublineal. Variantes paralelas han sido exploradas en GPU: Hung et al. [Hung2015] paralelizaron BMH multi-patrón en GPGPU para filtrado de paquetes; Shenoy et al. [Shenoy2016] estudiaron la familia BM con dynamic parallelism en Kepler; y más recientemente Ozsoy et al. [Ozsoy2025] presentaron CUSMART, una librería CUDA para matching en GPU. Faro y Külekci [Faro2013] propusieron una variante SIMD de BMH, antecedente conceptual del enfoque vectorizado con NumPy/JAX que usamos aquí.

### B. Aceleradores de Python

Cython [Behnel2011] es el puente Python→C más maduro; permite tipado estático, compilación a C y soporte para OpenMP. NumPy [vanderWalt2011] introdujo el arreglo n-dimensional como estructura para cálculo numérico vectorizado. JAX [Bradbury2018] extiende NumPy con diferenciación automática y compilación JIT para CPU/GPU/TPU; Alsubeihi et al. [Alsubeihi2024] reportaron aceleraciones de hasta 300× de JAX sobre NumPy en ecuaciones de transporte, aunque en cargas numéricas batched. Ray [Moritz2018] es un framework distribuido para aplicaciones de IA; Shirako et al. [Shirako2022] lo usan como runtime para paralelización automática de programas Python heterogéneos.

### C. Eficiencia energética en HPC

La medición de consumo energético en HPC se basa típicamente en Intel RAPL [Hackenberg2013], que expone contadores por dominio (core, uncore, DRAM). Sin embargo, RAPL es específico de CPUs Intel y no funciona en AMD ni en Windows sin software adicional. Codecarbon [Fischer2025] es una librería multiplataforma que estima el consumo a partir del TDP del CPU y la carga, y las emisiones de CO₂ equivalentes. Zhou et al. [Zhou2020] propusieron metodologías de benchmarking energético reproducible para HPC que inspiran nuestro protocolo de medición por-técnica.

### D. Docker para reproducibilidad científica

Boettiger [Boettiger2015] argumentó que los contenedores Docker son el mecanismo más efectivo para encapsular y reproducir entornos computacionales científicos. En HPC, los contenedores resuelven el problema de la portabilidad de binarios compilados (como las extensiones Cython) entre sistemas operativos y versiones de Python.

---

## III. Solución Propuesta

### A. Metodología

#### 1) Problema y dataset

Se busca un patrón $P$ de longitud $m$ dentro de un texto $T$ de longitud $n$ usando el algoritmo BMH. El texto son los primeros 100 millones de decimales de π (descargados desde el MIT [MIT pi]), almacenados como archivo ASCII de 100 MB. El patrón se extrae de una posición conocida (escenario A) o se sintetiza a partir del nombre del autor y se verifica su inexistencia (escenario B, peor caso).

#### 2) Técnicas evaluadas

Se implementaron cinco (más una variante paralela) técnicas, todas retornando el índice de la primera ocurrencia o -1:

- **Python puro** (línea base): implementación interpretada de BMH con tabla de saltos como diccionario.
- **NumPy**: conversión del texto a `np.uint8` y búsqueda por ventanas deslizantes con `sliding_window_view` + comparación vectorizada por bloques de 4 M. Notar que al vectorizar se pierde la tabla de saltos BMH; esta versión es realmente un sliding-window vectorizado inspirado en BMH (ver Sección V).
- **Cython secuencial**: compilación del mismo algoritmo BMH a C con tipado estático (`cdef`, `nogil`) y tabla de saltos como arreglo C de 256 enteros.
- **Cython + OpenMP**: división del texto en 4 chunks solapados y búsqueda paralela con `prange` de Cython, reducción del mínimo índice encontrado.
- **JAX**: conversión del texto a `jnp.uint8` y búsqueda por correlación vectorizada (`vmap` sobre posiciones iniciales, compilado con `@jax.jit`). Procesamiento por bloques de 2 M para acotar memoria.
- **Ray**: división del texto en 4 chunks solapados y lanzamiento de un task Ray por chunk, cada uno ejecutando BMH Cython secuencial. Para evitar el overhead de IPC al pasar 100 MB a cada worker, el texto se deposita una sola vez en el object store de Ray (`ray.put`) o, en el fallback Windows, en una región de `multiprocessing.shared_memory.SharedMemory` que cada worker mapea sin copia (zero-copy). El `Pool` de workers se persiste entre llamadas para no pagar el costo de spawn en cada corrida. En el entorno Windows/Python 3.14 del autor, Ray no tiene wheels publicados, por lo que se usa `multiprocessing.Pool` + `SharedMemory` como fallback transparente con la misma semántica. Dentro del contenedor Docker (Python 3.11) sí se usa Ray nativo.

#### 3) Métricas

Para cada técnica y escenario se miden:

- **Tiempo de ejecución** con `time.perf_counter()`.
- **Energía estimada** con codecarbon (un `EmissionsTracker` por técnica para aislar consumos). En ausencia de RAPL (CPU AMD + Windows), codecarbon estima el consumo a partir del TDP y la carga de CPU.
- **Corrección**: el índice retornado debe coincidir entre todas las técnicas.

#### 4) Entorno experimental

- CPU: AMD Ryzen 5 8640HS, 6 núcleos / 12 hilos lógicos, 3.5 GHz.
- RAM: 20 GB. OS: Windows 11. Python: 3.14.3 (local) / 3.11 (Docker).
- OpenMP: 4 threads. Ray: 4 chunks. Backend JAX: CPU (sin GPU NVIDIA).
- codecarbon: estimación por TDP (sin Intel Power Gadget).

### B. Escenarios Experimentales

#### 1) Escenario A: patrón encontrado

El patrón son los 20 dígitos de π comenzando en la posición 50 000 000. Todas las técnicas deben retornar el índice 50 000 000.

#### 2) Escenario B: patrón no encontrado (peor caso)

El patrón se construye concatenando los códigos ASCII del nombre del autor ("Carlos Ojeda" → "6797114108111115327910610110097", 31 dígitos). Se verifica que no aparece en los 100 M dígitos, por lo que toda técnica debe recorrer el texto completo y retornar -1.

#### 3) Escenario Docker: Ray, tar, image, save/load

Para garantizar la reproducibilidad, toda la aplicación se empaqueta en una imagen Docker multi-stage (Python 3.11-slim + GCC + libgomp1) que:

- Compila la extensión Cython con `-fopenmp` en build time.
- Descarga los 100 M de π en build time (cacheable).
- Ejecuta el benchmark completo al instanciar el contenedor.

Se documentan tres escenarios Docker pedidos en trabajo.md:

- **IMAGE**: `docker build` construye la imagen; `docker run --cpus=4` ejecuta el benchmark dentro del contenedor montando `./resultados`.
- **TAR**: `docker build -o type=tar,dest=...` vuelca el sistema de archivos de la imagen a un tarball para auditoría.
- **SAVE/LOAD**: `docker save` serializa la imagen (capas + manifesto) a un archivo portable; `docker load` la restaura en otro host sin registry.

El `setup.py` es multiplataforma: detecta `sys.platform` y usa `/openmp` (MSVC) o `-fopenmp` (GCC). El mismo archivo compila en la máquina Windows del autor y dentro del contenedor Linux.

---

## IV. Resultados

### A. Tabla consolidada

La Tabla I resume tiempo, energía y speedup para ambos escenarios. La energía se reporta en Wh (1 kWh = 1000 Wh) para legibilidad. El speedup se calcula respecto a Python puro en cada escenario.

**Tabla I. Resultados consolidados (n = 100 M dígitos de π, 4 threads/chunks).**

| Técnica | A: tiempo (s) | A: energía (Wh) | A: speedup | B: tiempo (s) | B: energía (Wh) | B: speedup |
|---|---:|---:|---:|---:|---:|---:|
| Python Puro | 0.6139 | 0.0102 | 1.00× | 1.0435 | 0.0244 | 1.00× |
| NumPy | 1.2160 | 0.0272 | 0.50× | 2.7554 | 0.0182 | 0.38× |
| Cython Secuencial | 0.0183 | 0.0065 | 33.6× | 0.0314 | 0.0068 | 33.3× |
| Cython + OpenMP | **0.0126** | **0.0067** | **48.7×** | **0.0099** | **0.0066** | **105.6×** |
| JAX (CPU) | 0.2900 | 0.0083 | 2.12× | 0.6477 | 0.0106 | 1.61× |
| Ray/multiproc+SHM | 0.0994 | 0.0073 | 6.18× | 0.0858 | 0.0070 | 12.16× |

Todas las técnicas retornaron el índice correcto (50 000 000 en A; -1 en B), verificando la corrección.

### B. Tiempo de ejecución

La Fig. 1 (`t2_tiempo_A.png` / `t2_tiempo_B.png`) muestra los tiempos absolutos por escenario. Cython+OpenMP es consistently el más rápido (9–13 ms), seguido por Cython secuencial (18–31 ms) y Ray/multiprocessing (86–99 ms). La ventaja de Cython+OpenMP sobre Cython secuencial es modesta en el escenario A (1.5×) porque el patrón se encuentra al 50% del texto y la versión secuencial detiene temprano; pero en el peor caso B la ventaja crece a 3.2× porque todas las técnicas recorren el texto completo y el paralelismo de 4 cores se aprovecha al máximo.

### C. Consumo energético

La Fig. 2 (`t2_energia_A.png` / `t2_energia_B.png`) muestra el consumo estimado por codecarbon. El patrón sigue al tiempo: Cython (sec y OpenMP) consumen ~0.0065–0.0068 Wh por su ejecución ultrarrápida. Ray/multiprocessing consume 0.0070–0.0073 Wh, ligeramente superior por mantener 4 procesos activos pero todavía muy eficiente. NumPy es el que más consume en A (0.0272 Wh) por mantener varios núcleos activos más tiempo sin beneficio. Python puro en B consume 0.0244 Wh, el doble que en A, por recorrer el texto completo.

### D. Speedup

La Fig. 3 (`t2_speedup_A.png` / `t2_speedup_B.png`) muestra el speedup en escala logarítmica. Cython+OpenMP alcanza 48.7× (A) y 105.6× (B). Cython secuencial 33.6× / 33.3×. Ray/multiprocessing 6.18× / 12.16×. JAX (CPU) 2.12× / 1.61×. NumPy es más lento que Python puro (speedup < 1) debido a su overhead de vectorización (ver Sección V).

La Fig. 4 (`t2_speedup_combined.png`) compara ambos escenarios. Notablemente, el speedup de Cython+OpenMP y Ray es mayor en el peor caso (B) porque el patrón inexistente obliga a todas las técnicas a recorrer el texto completo, eliminando la ventaja de detención temprana que beneficia a las versiones no paralelas en A.

### E. Energía combinada

La Fig. 5 (`t2_energia_combined.png`) compara el consumo energético A vs B. Se observa que las técnicas basadas en Cython (sec, OpenMP y Ray/multiproc) mantienen un consumo casi constante (~0.0065–0.0073 Wh) en ambos escenarios gracias a su ejecución rápida, mientras que Python puro y JAX consumen más energía en B (mayor tiempo de recorrido completo).

---

## V. Discusiones

### A. Por qué NumPy es más lento que Python puro

Contraintuitivamente, NumPy resultó más lento que Python puro (0.72× / 0.40×). La razón es que la búsqueda de patrones es una operación **dependiente de datos**: el algoritmo BMH usa una tabla de saltos para avanzar el patrón de forma no uniforme, saltando múltiples posiciones cuando hay un mismatch. Esta lógica condicional no es vectorizable sin perder la heurística de saltos.

Al vectorizar con `sliding_window_view`, NumPy compara **todas** las ventanas posibles, sin aprovechar los saltos. Para un texto de 100 M y un patrón de 20 dígitos, esto significa ~100 M comparaciones de ventanas de 20 elementos, mientras que BMH con saltos realiza del orden de $n/m$ comparaciones en caso promedio. El overhead de crear las ventanas y la comparación vectorizada supera al beneficio de la vectorización para este problema.

Esto confirma que la vectorización brilla en operaciones **independientes de datos** (aritmética elemento a elemento, reducciones), pero no en algoritmos con control de flujo dependiente del contenido.

### B. Por qué JAX (CPU) no brilla aquí

JAX alcanzó un speedup modesto de 2.40× (A) / 1.49× (B). Dos factores limitan su rendimiento:

1. **Backend CPU**: JAX está diseñado para GPU/TPU; en CPU, el overhead de despacho de operaciones XLA y la transferencia host↔device (incluso dentro de la misma máquina) penaliza cada llamada. Sin GPU NVIDIA disponible (`jax.default_backend() == 'cpu'`), no se puede evaluar el caso de uso óptimo de JAX.
2. **Naturaleza del problema**: al igual que NumPy, la búsqueda de patrones no se beneficia de la vectorización sin perder los saltos BMH. La versión JAX implementada usa correlación por `vmap`, que es menos eficiente que el sliding-window de NumPy porque recompila por tamaño de bloque.

Sin embargo, JAX consumió menos energía que NumPy en el escenario B (0.0117 Wh vs 0.0182 Wh), lo que sugiere que su JIT reduce el trabajo de despacho aunque el tiempo total sea mayor. Este es un punto válido para futuros trabajos: JAX con GPU podría comportarse muy distinto.

### C. Ray: overhead de IPC y cómo mitigarlo

Ray/multiprocessing obtuvo un speedup de 6.18× (A) y 12.16× (B), posicionándose como la tercera técnica más rápida después de Cython+OpenMP y Cython secuencial. Sin embargo, achieving este resultado requirió tres optimizaciones clave que merecen discusión:

1. **Memoria compartida (zero-copy)**: la implementación naif que pasaba los 100 MB completos del texto a cada worker via pickle resultaba en 400 MB de serialización + IPC por corrida, dominando completamente el tiempo (3.2 s, peor que Python puro). Al depositar el texto una sola vez en `SharedMemory` (Windows) o en el object store de Ray (`ray.put`, Linux), cada worker mapea su porción sin copia, reduciendo el overhead de IPC de O(n) a O(1) por worker.

2. **Pool persistente**: en Windows, `multiprocessing` usa `spawn` (no `fork`), por lo que cada nuevo proceso worker re-importa el intérprete Python + todas las librerías + la extensión Cython compilada, con un costo fijo de ~600 ms por worker (~2.4 s para 4 workers). Al pre-crear el `Pool` en una fase de warm-up fuera del cronómetro y reutilizarlo entre llamadas, este costo se paga una sola vez.

3. **Slice en el padre + Cython en el worker**: cada worker recibe solo su chunk de 25 MB (no el texto completo) y ejecuta la versión Cython secuencial compilada a C, combinando la velocidad de C con el paralelismo de procesos.

Aún con estas optimizaciones, Ray/multiprocessing es 5–8× más lento que Cython+OpenMP. La razón es que OpenMP paraleliza dentro del mismo proceso (memoria compartida sin IPC, threads ligeros), mientras que Ray/multiprocessing debe orquestar procesos separados con despacho de tareas. La ventaja teórica de Ray es su escalabilidad a multi-nodo: en un cluster de N máquinas, Ray distribuiría los chunks entre nodos sin cambios de código, mientras que OpenMP está limitado a un solo nodo. Para este benchmark single-node, OpenMP domina; para un escenario distribuido real, Ray sería la opción adecuada.

El patrón de uso de Ray sigue el taller de Luis Veas (Clase 1 HPC, INFO335): `@ray.remote(num_cpus=1)` + `futuros = [tarea.remote(...) for ...]` + `ray.get(futuros)`, con la adaptación de `ray.put` para compartir el texto grande.

### D. Por qué Cython+OpenMP es el ganador

Cython+OpenMP combina las ventajas de:

- **Tipado estático y compilación a C**: elimina el overhead del intérprete Python y permite optimizaciones del compilador.
- **Tabla de saltos BMH preservada**: a diferencia de NumPy/JAX, la versión Cython mantiene la heurística de saltos original, reduciendo el número de comparaciones.
- **Paralelismo de memoria compartida**: OpenMP divide el texto entre 4 threads del mismo proceso, sin overhead de IPC ni serialización (los datos están en memoria compartida).
- **`nogil`**: libera el GIL de Python, permitiendo paralelismo real.

El consumo energético mínimo se debe a que termina en ~10 ms, por lo que el CPU apenas tiene tiempo de consumir energía. Esto refuerza la idea de que en HPC la optimización del tiempo también es optimización de la energía.

### E. Limitaciones de la medición de energía

Codecarbon en Windows + CPU AMD no puede usar RAPL, por lo que estima el consumo a partir del TDP nominal del CPU y la carga reportada. Esto da valores estimados (del orden de $10^{-5}$ kWh por técnica), no mediciones físicas directas. Fischer [Fischer2025] validó codecarbon frente a wattmetros externos encontrando correlación pero con margen de error. Para mediciones más precisas sería necesario:

- Correr dentro del contenedor Docker Linux con `pyJoules` y un CPU Intel (RAPL por dominio).
- O usar un wattímetro físico en el host.

Aún con esta limitación, las mediciones son útiles para **comparar relativas** entre técnicas, que es el objetivo del benchmark.

### F. Reproducibilidad y Docker

El `.pyd` compilado en Windows (CPython 3.14) no es portable a Linux ni a otra versión de Python. El contenedor Docker resuelve esto compilando dentro del entorno Linux/Python 3.11 con GCC y `-fopenmp`. El `setup.py` multiplataforma permite que el mismo código fuente compile en ambos entornos. Los escenarios `tar` (auditoría del sistema de archivos), `image` (ejecución directa) y `save/load` (portabilidad sin registry) cubren los casos de uso pedidos en trabajo.md.

---

## VI. Conclusiones

Se evaluaron cinco técnicas de HPC para la búsqueda BMH sobre 100 millones de decimales de π, midiendo tiempo y energía estimada en dos escenarios. Los hallazgos principales son:

1. **Cython+OpenMP es la técnica óptima** para esta carga de trabajo single-node, con speedup de 49×–106× y el menor consumo energético (~0.0066 Wh). Combina compilación a C, paralelismo de memoria compartida y preservación de la heurística de saltos BMH.
2. **Ray/multiprocessing con memoria compartida** logra un speedup sólido de 6×–12× con consumo energético cercano a Cython (0.0070–0.0073 Wh), validando que las optimizaciones de zero-copy y Pool persistente son esenciales para evitar el overhead de IPC. Su valor real está en la escalabilidad multi-nodo.
3. **La vectorización (NumPy, JAX) no es adecuada para búsqueda de patrones** porque la heurística de saltos de BMH es dependiente de datos y no vectorizable sin perder su ventaja sublineal. NumPy fue más lento que Python puro.
4. **JAX en CPU tiene overhead** que lo hace subóptimo sin GPU; su speedup modesto (2.1×) sugiere que con GPU podría comportarse muy distinto, lo que queda como trabajo futuro.
5. **La energía sigue al tiempo**: las técnicas más rápidas son también las más eficientes, validando que optimizar tiempo en HPC es optimizar energía.
6. **Docker garantiza reproducibilidad**: el empaquetamiento multiplataforma con `setup.py` adaptativo y los escenarios `tar/image/save/load` cubren los casos de uso pedidos.

Como trabajo futuro se plantea: (a) re-evaluar JAX con GPU NVIDIA; (b) usar Ray en un cluster multi-nodo real; (c) medir energía con RAPL en un servidor Intel Linux; (d) explorar variantes SIMD de BMH [Faro2013] vía intrínsecas en Cython.

---

## Referencias

[Horspool1980] R. N. Horspool, "Practical Fast Searching in Strings," *Software: Practice and Experience*, vol. 10, no. 6, pp. 501–506, 1980. doi: 10.1002/spe.4380100608.

[Mahmoud1997] H. Mahmoud, R. T. Smythe, M. Régnier, "Analysis of Boyer-Moore-Horspool String-Matching Heuristic," *Random Structures & Algorithms*, vol. 10, no. 1-2, pp. 169–186, 1997.

[Behnel2011] S. Behnel, R. Bradshaw, C. Citro, L. Dalcín, D. S. Seljebotn, K. Smith, "Cython: The Best of Both Worlds," *Computing in Science & Engineering*, vol. 13, no. 2, pp. 31–39, 2011. doi: 10.1109/MCSE.2010.118.

[vanderWalt2011] S. van der Walt, C. Colbert, G. Varoquaux, "The NumPy Array: A Structure for Efficient Numerical Computation," *Computing in Science & Engineering*, vol. 13, no. 2, pp. 22–30, 2011. doi: 10.1109/MCSE.2011.37.

[Bradbury2018] J. Bradbury, R. Frostig, P. Hawkins, M. J. Johnson, C. Leary, D. Maclaurin, G. Necula, A. Paszke, J. VanderPlas, S. Wanderman-Milne, Q. Zhang, "JAX: Composable Transformations of Python+NumPy Programs," 2018. http://github.com/google/jax

[Moritz2018] P. Moritz, R. Nishihara, S. Wang, A. Tumanov, R. Liaw, E. Liang, M. Elibol, Z. Yang, W. Paul, M. I. Jordan, I. Stoica, "Ray: A Distributed Framework for Emerging AI Applications," in *13th USENIX OSDI*, pp. 561–577, 2018.

[Shirako2022] J. Shirako, A. Hayashi, S. R. Paul, A. Tumanov, V. Sarkar, "Automatic Parallelization of Python Programs for Distributed Heterogeneous Computing," arXiv:2203.06233, 2022.

[Alsubeihi2024] M. Alsubeihi, A. Jessop, B. Moseley, C. P. Fonte, A. K. Rajagopalan, "Modern, Efficient, and Differentiable Transport Equation Models using JAX," arXiv:2411.00742, 2024.

[Hung2015] C.-L. Hung, P.-C. Wu, H.-H. Wang, et al., "Efficient Parallel Multi-Pattern Matching Using GPGPU Acceleration for Packet Filtering," in *IEEE HPCC*, 2015.

[Shenoy2016] S. S. Shenoy, U. S. Nayak, et al., "Swift-A Performance Accelerated Optimized String Matching Algorithm for NVIDIA GPUs," in *IEEE ISPA*, 2016.

[Ozsoy2025] A. Ozsoy, M. Nazli, O. Cankur, et al., "CUSMART: Effective Parallelization of String Matching Algorithms Using GPGPU Accelerators," *Frontiers of Information Technology*, 2025. IEEE.

[Faro2013] S. Faro, M. O. Kůlekci, "Towards a Smart and Fast Variant of the Boyer-Moore-Horspool Algorithm Using SIMD Instructions," in *Prague Stringology Conference*, 2013.

[Hackenberg2013] D. Hackenberg, R. Schöne, T. Ilsche, D. Molka, J. Schuchart, R. Geyer, "An Energy Efficiency Feature Survey of the Intel Haswell Processor," in *IEEE IPDPSW*, 2015. doi: 10.1109/IPDPSW.2015.70.

[Zhou2020] W. Zhou, et al., "Energy Efficiency Measurement and Benchmarking for HPC Systems," *IEEE Trans. Parallel and Distributed Systems*, 2020.

[Patel2019] T. Patel, et al., "Energy-Aware Computing for HPC: A Survey and Taxonomy," *IEEE Trans. Computers*, 2019.

[Fischer2025] R. Fischer, "Ground-Truthing AI Energy Consumption: Validating CodeCarbon Against External Measurements," arXiv:2509.22092, 2025.

[Boettiger2015] C. Boettiger, "An Introduction to Docker for Reproducible Research," *ACM SIGOPS Operating Systems Review*, vol. 49, no. 1, pp. 71–79, 2015. doi: 10.1145/2723872.2723882.

[MIT pi] MIT, "One billion digits of Pi," https://stuff.mit.edu/afs/sipb/contrib/pi/pi-billion.txt

---

*Apéndice: código fuente, Dockerfile, gráficos y datos crudos disponibles en el repositorio público: https://github.com/carlos-ojeda01/tarea_02_hpc (carpeta `tarea_02_hpc/`).*