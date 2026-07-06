"""Generador del articulo IEEE en PDF usando reportlab.

Produce un PDF con layout de 2 columnas (estilo IEEE conference paper),
tipografia Times, titulo centrado, autor, resumen en italico,
secciones numeradas, tabla de resultados y referencias.

Uso:
    python generar_pdf_ieee.py
Salida:
    articulo_ieee.pdf
"""
import os
import re
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib import colors
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
    Table, TableStyle, Image, NextPageTemplate, PageBreak,
    HRFlowable, KeepTogether,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

OUT = "articulo_ieee.pdf"
IMG_DIR = "resultados"

# ---------------------------------------------------------------------------
# Datos del paper (extraidos del .md para mantener una sola fuente de verdad)
# ---------------------------------------------------------------------------
TITLE = ("Evaluación Comparativa de Técnicas de Alto Rendimiento "
         "para la Búsqueda de Patrones en Decimales de Pi: "
         "Python, NumPy, Cython, OpenMP, JAX y Ray")

AUTHOR = "Carlos Ojeda"
AFFIL = "Magíster en Informática — Computación de Alto Rendimiento (HPC)"
REPO = "https://github.com/carlos-ojeda01/tarea_02_hpc"

ABSTRACT = (
    "Este trabajo evalúa cinco enfoques de computación de alto rendimiento "
    "(HPC) para la búsqueda exacta de patrones sobre 100 millones de "
    "decimales de π mediante el algoritmo Boyer-Moore-Horspool (BMH). "
    "Se comparan una línea base interpretada en Python, una versión "
    "vectorizada con NumPy, una implementación compilada con Cython en "
    "sus variantes secuencial y paralela con OpenMP, una versión "
    "vectorizada y JIT-compilada con JAX, y una versión paralela "
    "distribuida con Ray (con fallback a multiprocessing+SharedMemory "
    "en Windows). Para cada técnica se miden el tiempo de ejecución y "
    "el consumo energético estimado mediante codecarbon, en dos "
    "escenarios: patrón encontrado en una posición conocida y patrón "
    "inexistente (peor caso). Los resultados muestran que Cython+OpenMP "
    "alcanza el mayor speedup (49×–106×) y el menor consumo energético, "
    "seguido por Ray/multiprocessing con 6×–12× gracias al uso de "
    "memoria compartida para evitar el overhead de IPC. Las técnicas "
    "vectorizadas (NumPy, JAX) sufren overhead en CPU para esta carga "
    "de trabajo de búsqueda de cadenas. Adicionalmente, se empaqueta "
    "toda la aplicación en un contenedor Docker multiplataforma para "
    "garantizar la reproducibilidad, documentando los escenarios "
    "experimentales de imagen, tarball y save/load."
)

KEYWORDS = ("Boyer-Moore-Horspool, HPC, Cython, OpenMP, JAX, Ray, "
            "codecarbon, Docker, búsqueda de patrones, eficiencia energética")


def build_styles():
    ss = getSampleStyleSheet()
    styles = {}

    styles["Title"] = ParagraphStyle(
        "Title", parent=ss["Title"],
        fontName="Times-Bold", fontSize=18, leading=22,
        alignment=TA_CENTER, spaceAfter=4,
    )
    styles["Author"] = ParagraphStyle(
        "Author", parent=ss["Normal"],
        fontName="Times-Roman", fontSize=11, leading=14,
        alignment=TA_CENTER, spaceAfter=2,
    )
    styles["Affil"] = ParagraphStyle(
        "Affil", parent=ss["Normal"],
        fontName="Times-Italic", fontSize=9, leading=11,
        alignment=TA_CENTER, spaceAfter=2,
    )
    styles["Repo"] = ParagraphStyle(
        "Repo", parent=ss["Normal"],
        fontName="Times-Roman", fontSize=8, leading=10,
        alignment=TA_CENTER, spaceAfter=8,
    )
    styles["Abstract"] = ParagraphStyle(
        "Abstract", parent=ss["Normal"],
        fontName="Times-BoldItalic", fontSize=8.5, leading=11,
        alignment=TA_JUSTIFY, leftIndent=0, rightIndent=0,
    )
    styles["AbstractLabel"] = ParagraphStyle(
        "AbstractLabel", parent=ss["Normal"],
        fontName="Times-Bold", fontSize=8.5, leading=11,
    )
    styles["Keywords"] = ParagraphStyle(
        "Keywords", parent=ss["Normal"],
        fontName="Times-BoldItalic", fontSize=8.5, leading=11,
        spaceBefore=4,
    )
    styles["H1"] = ParagraphStyle(
        "H1", parent=ss["Heading1"],
        fontName="Times-Bold", fontSize=10, leading=12,
        spaceBefore=8, spaceAfter=3,
        alignment=TA_CENTER,  # IEEE: títulos de sección centrados
    )
    styles["H2"] = ParagraphStyle(
        "H2", parent=ss["Heading2"],
        fontName="Times-Italic", fontSize=9, leading=11,
        spaceBefore=5, spaceAfter=2, alignment=TA_LEFT,
    )
    styles["Body"] = ParagraphStyle(
        "Body", parent=ss["Normal"],
        fontName="Times-Roman", fontSize=9, leading=11,
        alignment=TA_JUSTIFY, firstLineIndent=10, spaceAfter=3,
    )
    styles["BodyNoIndent"] = ParagraphStyle(
        "BodyNoIndent", parent=ss["Normal"],
        fontName="Times-Roman", fontSize=9, leading=11,
        alignment=TA_JUSTIFY, firstLineIndent=0, spaceAfter=3,
    )
    styles["Caption"] = ParagraphStyle(
        "Caption", parent=ss["Normal"],
        fontName="Times-Bold", fontSize=8, leading=10,
        alignment=TA_CENTER, spaceBefore=4, spaceAfter=6,
    )
    styles["Ref"] = ParagraphStyle(
        "Ref", parent=ss["Normal"],
        fontName="Times-Roman", fontSize=7.5, leading=9,
        alignment=TA_JUSTIFY, leftIndent=12, firstLineIndent=-12,
        spaceAfter=2,
    )
    return styles


def two_column_doc():
    """Crea un BaseDocTemplate con layout IEEE de 2 columnas en Letter."""
    doc = BaseDocTemplate(
        OUT, pagesize=LETTER,
        leftMargin=0.6 * inch, rightMargin=0.6 * inch,
        topMargin=0.6 * inch, bottomMargin=0.6 * inch,
        title="Benchmark HPC BMH - Tarea 2",
        author="Carlos Ojeda",
    )

    # Columna izquierda y derecha (IEEE de 2 columnas)
    frame_w = (LETTER[0] - 0.6 * inch * 2 - 0.3 * inch) / 2  # gap 0.3"
    frame_h = LETTER[1] - 0.6 * inch * 2

    # Frame ancho para título/autor/resumen (primera "sección")
    full_frame = Frame(
        0.6 * inch, LETTER[1] - 0.6 * inch - frame_h,
        LETTER[0] - 1.2 * inch, frame_h, id="full",
        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
    )
    # Dos columnas para el cuerpo
    left_frame = Frame(
        0.6 * inch, 0.6 * inch, frame_w, frame_h, id="left",
        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
    )
    right_frame = Frame(
        0.6 * inch + frame_w + 0.3 * inch, 0.6 * inch, frame_w, frame_h,
        id="right", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0,
    )

    doc.addPageTemplates([
        PageTemplate(id="Full", frames=[full_frame]),
        PageTemplate(id="TwoCol", frames=[left_frame, right_frame]),
    ])
    return doc


def fig(path, width=3.0 * inch, caption=None, styles=None):
    """Crea un flowable Image + caption opcional, centrado."""
    items = []
    if os.path.exists(path):
        img = Image(path, width=width, height=width * 0.5)
        img.hAlign = "CENTER"
        items.append(img)
    if caption and styles:
        items.append(Paragraph(caption, styles["Caption"]))
    return KeepTogether(items)


def results_table(styles):
    """Tabla I de resultados consolidados (estilo IEEE)."""
    data = [
        ["Técnica", "A: t (s)", "A: Wh", "A: Sp", "B: t (s)", "B: Wh", "B: Sp"],
        ["Python Puro", "0.614", "0.010", "1.00x", "1.043", "0.024", "1.00x"],
        ["NumPy", "1.216", "0.027", "0.50x", "2.755", "0.018", "0.38x"],
        ["Cython Sec.", "0.018", "0.007", "33.6x", "0.031", "0.007", "33.3x"],
        ["Cython+OMP", "0.013", "0.007", "48.7x", "0.010", "0.007", "105.6x"],
        ["JAX (CPU)", "0.290", "0.008", "2.12x", "0.648", "0.011", "1.61x"],
        ["Ray/mp+SHM", "0.099", "0.007", "6.18x", "0.086", "0.007", "12.16x"],
    ]
    tbl = Table(data, colWidths=[0.95*inch, 0.5*inch, 0.42*inch, 0.45*inch,
                                 0.5*inch, 0.42*inch, 0.5*inch])
    tbl.setStyle(TableStyle([
        ("FONT", (0, 0), (-1, 0), "Times-Bold", 7),
        ("FONT", (0, 1), (-1, -1), "Times-Roman", 7),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#f5f5f5")]),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    cap = Paragraph("TABLE I. Resultados consolidados (n=100M, 4 threads/chunks)",
                    styles["Caption"])
    return KeepTogether([tbl, cap])


def refs(styles):
    """Lista de referencias estilo IEEE."""
    items = [Paragraph("REFERENCIAS", styles["H1"])]
    refs_list = [
        "[1] R. N. Horspool, \"Practical Fast Searching in Strings,\" "
        "Software: Practice and Experience, vol. 10, no. 6, pp. 501-506, 1980.",
        "[2] H. Mahmoud, R. Smythe, M. Regnier, \"Analysis of BMH String-"
        "Matching Heuristic,\" Random Structures & Algorithms, vol. 10, 1997.",
        "[3] S. Behnel et al., \"Cython: The Best of Both Worlds,\" "
        "Computing in Science & Engineering, vol. 13, no. 2, pp. 31-39, 2011.",
        "[4] S. van der Walt, C. Colbert, G. Varoquaux, \"The NumPy Array: "
        "A Structure for Efficient Numerical Computation,\" IEEE CiSE, 2011.",
        "[5] J. Bradbury et al., \"JAX: Composable Transformations of "
        "Python+NumPy Programs,\" github.com/google/jax, 2018.",
        "[6] P. Moritz et al., \"Ray: A Distributed Framework for Emerging "
        "AI Applications,\" USENIX OSDI, pp. 561-577, 2018.",
        "[7] J. Shirako et al., \"Automatic Parallelization of Python "
        "Programs for Distributed Heterogeneous Computing,\" arXiv:2203.06233, 2022.",
        "[8] M. Alsubeihi et al., \"Modern, Efficient, Differentiable "
        "Transport Equation Models using JAX,\" arXiv:2411.00742, 2024.",
        "[9] C.-L. Hung et al., \"Efficient Parallel Multi-Pattern Matching "
        "Using GPGPU Acceleration,\" IEEE HPCC, 2015.",
        "[10] S. S. Shenoy et al., \"Swift-A Performance Accelerated "
        "Optimized String Matching Algorithm for NVIDIA GPUs,\" IEEE ISPA, 2016.",
        "[11] A. Ozsoy et al., \"CUSMART: Effective Parallelization of "
        "String Matching Using GPGPU,\" Frontiers of IT, 2025.",
        "[12] S. Faro, M. O. Kulekci, \"Towards a Smart and Fast Variant "
        "of BMH Using SIMD Instructions,\" Prague Stringology Conf., 2013.",
        "[13] D. Hackenberg et al., \"An Energy Efficiency Feature Survey "
        "of the Intel Haswell Processor,\" IEEE IPDPSW, 2015.",
        "[14] W. Zhou et al., \"Energy Efficiency Measurement and "
        "Benchmarking for HPC Systems,\" IEEE TPDS, 2020.",
        "[15] T. Patel et al., \"Energy-Aware Computing for HPC: A Survey "
        "and Taxonomy,\" IEEE Trans. Computers, 2019.",
        "[16] R. Fischer, \"Ground-Truthing AI Energy Consumption: "
        "Validating CodeCarbon Against External Measurements,\" arXiv:2509.22092, 2025.",
        "[17] C. Boettiger, \"An Introduction to Docker for Reproducible "
        "Research,\" ACM SIGOPS OSR, vol. 49, no. 1, pp. 71-79, 2015.",
        "[18] MIT, \"One billion digits of Pi,\" stuff.mit.edu/afs/sipb/"
        "contrib/pi/pi-billion.txt.",
    ]
    for r in refs_list:
        items.append(Paragraph(r, styles["Ref"]))
    return items


def build():
    styles = build_styles()
    doc = two_column_doc()
    story = []

    # ---- Cabecera: titulo + autor + resumen (frame ancho) ----
    story.append(Paragraph(TITLE, styles["Title"]))
    story.append(Paragraph(AUTHOR, styles["Author"]))
    story.append(Paragraph(AFFIL, styles["Affil"]))
    story.append(Paragraph(REPO, styles["Repo"]))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.black,
                            spaceBefore=2, spaceAfter=6))

    # Resumen (formato IEEE: "Abstract—" en bold, texto en italic)
    story.append(Paragraph(
        f'<b>Abstract</b>- {ABSTRACT}', styles["Abstract"]))
    story.append(Paragraph(
        f'<b>Index Terms</b>- {KEYWORDS}', styles["Keywords"]))

    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.black,
                            spaceBefore=2, spaceAfter=6))

    # ---- Cambio a 2 columnas para el cuerpo ----
    story.append(NextPageTemplate("TwoCol"))
    story.append(PageBreak())

    # I. Introducción
    story.append(Paragraph("I. Introducción", styles["H1"]))
    intro = [
        "La búsqueda exacta de patrones en cadenas de texto es una "
        "operación fundamental en bioinformática, minería de datos, "
        "seguridad de redes y procesamiento de logs a escala. Cuando el "
        "texto de entrada alcanza tamaños del orden de 10^8 caracteres "
        "o más, la elección de la técnica de implementación tiene un "
        "impacto decisivo no solo en el tiempo de ejecución sino también "
        "en el consumo energético del hardware, un aspecto cada vez más "
        "relevante en el contexto de la computación verde y la eficiencia "
        "en HPC [15].",

        "El algoritmo Boyer-Moore-Horspool (BMH) [1] es una de las "
        "heurísticas más populares para la búsqueda exacta de un patrón "
        "dentro de un texto, debido a su simplicidad y buen comportamiento "
        "promedio sublineal. Su núcleo consiste en comparar el patrón de "
        "derecha a izquierda contra ventanas del texto y desplazar el "
        "patrón según una tabla de saltos precomputada a partir del último "
        "carácter de cada ventana.",

        "Python es el lenguaje más utilizado en ciencia de datos, pero su "
        "naturaleza interpretada lo hace órdenes de magnitud más lento que "
        "C para cargas CPU-bound. Esto ha motivado un ecosistema de "
        "herramientas que aceleran Python: Cython [3] permite añadir "
        "tipado estático y compilar a C; NumPy [4] vectoriza operaciones "
        "sobre arreglos; JAX [5] aporta diferenciación automática y "
        "compilación JIT sobre aceleradores; y Ray [6] ofrece paralelismo "
        "de tareas distribuido. Sin embargo, cada técnica tiene un costo "
        "de overhead y un dominio de aplicabilidad distintos, por lo que "
        "es necesario evaluarlas empíricamente sobre una carga "
        "representativa.",

        "Este artículo extiende un trabajo previo (Tarea 1) que comparaba "
        "únicamente Python, Cython secuencial y Cython+OpenMP. Las "
        "contribuciones son: (1) ampliar el benchmark a cinco técnicas "
        "(Python, NumPy, Cython, Cython+OpenMP, JAX y Ray); (2) incorporar "
        "métricas de consumo energético con codecarbon; (3) empaquetar la "
        "aplicación en Docker multiplataforma; y (4) discutir las "
        "limitaciones de aplicar técnicas vectorizadas a un problema de "
        "búsqueda de cadenas.",
    ]
    for p in intro:
        story.append(Paragraph(p, styles["Body"]))

    # II. Trabajos Relacionados
    story.append(Paragraph("II. Trabajos Relacionados", styles["H1"]))
    story.append(Paragraph("A. Búsqueda de patrones y BMH", styles["H2"]))
    for p in [
        "El algoritmo BMH fue introducido por Horspool [1] como una "
        "simplificación de Boyer-Moore que retiene la heurística de tabla "
        "de saltos. Mahmoud et al. [2] analizaron su comportamiento "
        "probabilístico. Variantes paralelas han sido exploradas en GPU: "
        "Hung et al. [9] paralelizaron BMH multi-patrón en GPGPU; Shenoy "
        "et al. [10] estudiaron la familia BM con dynamic parallelism en "
        "Kepler; Ozsoy et al. [11] presentaron CUSMART. Faro y Külekci "
        "[12] propusieron una variante SIMD de BMH, antecedente conceptual "
        "del enfoque vectorizado con NumPy/JAX usado aquí.",
    ]:
        story.append(Paragraph(p, styles["Body"]))

    story.append(Paragraph("B. Aceleradores de Python", styles["H2"]))
    for p in [
        "Cython [3] es el puente Python→C más maduro. NumPy [4] introdujo "
        "el arreglo n-dimensional para cálculo vectorizado. JAX [5] "
        "extiende NumPy con diferenciación automática y JIT para "
        "CPU/GPU/TPU; Alsubeihi et al. [8] reportaron hasta 300× de "
        "aceleración de JAX sobre NumPy en cargas numéricas batched. "
        "Ray [6] es un framework distribuido para aplicaciones de IA; "
        "Shirako et al. [7] lo usan como runtime para paralelización "
        "automática de programas Python heterogéneos.",
    ]:
        story.append(Paragraph(p, styles["Body"]))

    story.append(Paragraph("C. Eficiencia energética y Docker", styles["H2"]))
    for p in [
        "La medición de consumo energético en HPC se basa típicamente en "
        "Intel RAPL [13], específico de CPUs Intel. Codecarbon [16] es "
        "multiplataforma y estima el consumo a partir del TDP del CPU y "
        "la carga. Zhou et al. [14] propusieron metodologías de "
        "benchmarking energético reproducible. Boettiger [17] argumentó "
        "que los contenedores Docker son el mecanismo más efectivo para "
        "encapsular y reproducir entornos científicos.",
    ]:
        story.append(Paragraph(p, styles["Body"]))

    # III. Solucion Propuesta
    story.append(Paragraph("III. Solución Propuesta", styles["H1"]))
    story.append(Paragraph("A. Metodología", styles["H2"]))
    for p in [
        "Se busca un patrón P de longitud m dentro de un texto T de "
        "longitud n=100 millones de decimales de π. El patrón se "
        "extrae de una posición conocida (escenario A) o se sintetiza "
        "a partir del nombre del autor y se verifica su inexistencia "
        "(escenario B, peor caso).",

        "Se implementaron seis técnicas: (1) Python puro interpretado "
        "con tabla de saltos como diccionario; (2) NumPy con "
        "sliding_window_view y comparación vectorizada por bloques de 4M; "
        "(3) Cython secuencial compilado a C con tipado estático y nogil; "
        "(4) Cython+OpenMP con prange sobre 4 chunks solapados; (5) JAX "
        "con vmap + jit y correlación por bloques de 2M (backend CPU); "
        "(6) Ray con 4 chunks, depositando el texto en el object store "
        "(ray.put) o en SharedMemory (fallback Windows) para zero-copy, "
        "con Pool persistente para evitar el costo de spawn en cada "
        "llamada. Cada worker ejecuta BMH Cython secuencial sobre su chunk.",

        "Para cada técnica se mide tiempo (perf_counter), energía "
        "(codecarbon, un EmissionsTracker por técnica) y corrección "
        "(índice retornado). Entorno: AMD Ryzen 5 8640HS, 6c/12t, "
        "Windows 11, Python 3.14, 4 threads/chunks, JAX backend CPU.",
    ]:
        story.append(Paragraph(p, styles["Body"]))

    story.append(Paragraph("B. Escenarios Experimentales", styles["H2"]))
    for p in [
        "Escenario A: patrón de 20 dígitos extraído de π en posición "
        "50M. Toda técnica debe retornar 50000000. Escenario B: patrón "
        "de 31 dígitos derivado del nombre del autor (ASCII concatenado), "
        "verificado inexistente; toda técnica recorre el texto completo y "
        "retorna -1. Escenario Docker: imagen multi-stage (Python 3.11 + "
        "GCC + libgomp1), con tar (auditoría del FS), image (docker run) "
        "y save/load (portabilidad sin registry). El setup.py detecta "
        "sys.platform y usa /openmp (MSVC) o -fopenmp (GCC).",
    ]:
        story.append(Paragraph(p, styles["Body"]))

    # IV. Resultados
    story.append(Paragraph("IV. Resultados", styles["H1"]))
    story.append(results_table(styles))
    for p in [
        "Todas las técnicas retornaron el índice correcto (50M en A; -1 "
        "en B). Cython+OpenMP es consistentemente el más rápido "
        "(9–13 ms), seguido por Cython secuencial (18–31 ms) y "
        "Ray/multiprocessing (86–99 ms). La ventaja de Cython+OpenMP "
        "sobre Cython secuencial es modesta en A (1.5×) porque el patrón "
        "se encuentra al 50% del texto, pero crece a 3.2× en B porque "
        "todas las técnicas recorren el texto completo.",

        "El consumo energético sigue al tiempo: Cython (sec y OMP) "
        "consumen ~0.0065–0.0068 Wh. Ray/multiprocessing 0.0070–0.0073 Wh. "
        "NumPy consume 0.027 Wh en A por mantener varios núcleos activos "
        "sin beneficio. Python puro en B consume 0.024 Wh, el doble que "
        "en A, por recorrer el texto completo.",
    ]:
        story.append(Paragraph(p, styles["Body"]))

    # Figuras
    story.append(fig(os.path.join(IMG_DIR, "t2_speedup_combined.png"),
                     width=3.2 * inch,
                     caption="Fig. 1. Speedup por técnica: escenario A vs B (escala log).",
                     styles=styles))
    story.append(fig(os.path.join(IMG_DIR, "t2_energia_combined.png"),
                     width=3.2 * inch,
                     caption="Fig. 2. Consumo energético estimado (Wh) por técnica: A vs B.",
                     styles=styles))
    story.append(fig(os.path.join(IMG_DIR, "t2_tiempo_A.png"),
                     width=3.2 * inch,
                     caption="Fig. 3. Tiempo de ejecución – escenario A (patrón encontrado).",
                     styles=styles))
    story.append(fig(os.path.join(IMG_DIR, "t2_tiempo_B.png"),
                     width=3.2 * inch,
                     caption="Fig. 4. Tiempo de ejecución – escenario B (peor caso).",
                     styles=styles))

    # V. Discusiones
    story.append(Paragraph("V. Discusiones", styles["H1"]))
    story.append(Paragraph("A. Por que NumPy es más lento que Python puro", styles["H2"]))
    for p in [
        "NumPy resulto más lento que Python puro (0.50x en A, 0.38x en B). "
        "Este resultado, contraintuitivo a primera vista, tiene una "
        "explicación algorítmica clara. La búsqueda de patrones con BMH "
        "es una operación dependiente de datos: la tabla de saltos "
        "precomputada permite avanzar el patrón de forma no uniforme, "
        "saltando múltiples posiciones cuando hay un mismatch en el "
        "último carácter. En el caso promedio, BMH realiza del orden de "
        "n/m comparaciones, donde n es la longitud del texto y m la del "
        "patrón.",

        "Esta lógica condicional -el avance depende del contenido del "
        "texto- no es vectorizable sin perder la heurística de saltos. "
        "Al usar sliding_window_view, NumPy materializa todas las "
        "ventanas posibles y las compara simultáneamente contra el "
        "patrón, sin aprovechar los saltos. Para n=100M y m=20, esto "
        "significa aproximadamente 100 millones de comparaciones de "
        "ventanas de 20 elementos cada una, mientras que BMH con saltos "
        "realiza del orden de n/m=5M comparaciones en caso promedio. "
        "El overhead de crear las ventanas (via strides) y la "
        "comparación vectorizada supera al beneficio de la vectorización.",

        "Esto confirma un principio fundamental de HPC: la vectorización "
        "brilla en operaciones independientes de datos (aritmética "
        "elemento a elemento, reducciones, transformadas), pero no en "
        "algoritmos con control de flujo dependiente del contenido. "
        "Faro y Kulekci [12] enfrentaron el mismo problema al diseñar "
        "una variante SIMD de BMH: tuvieron que sacrificar parte de la "
        "heurística de saltos para poder usar instrucciones vectoriales, "
        "logrando un speedup solo en casos específicos. El lesson "
        "learned es que no toda operación CPU-bound se beneficia de "
        "vectorización; la estructura del algoritmo es decisiva.",
    ]:
        story.append(Paragraph(p, styles["Body"]))

    story.append(Paragraph("B. JAX en CPU: overhead de despacho", styles["H2"]))
    for p in [
        "JAX alcanzó 2.12x (A) y 1.61x (B), un speedup modesto. Dos "
        "factores limitan su rendimiento en este entorno. Primero, el "
        "backend es CPU (sin GPU NVIDIA disponible, ver "
        "jax.default_backend()). JAX esta diseñado para GPU/TPU; en CPU, "
        "el overhead de despacho de operaciones XLA y la transferencia "
        "host–dispositivo (incluso dentro de la misma maquina) penaliza "
        "cada llamada. La compilación JIT añade además un costo fijo de "
        "tracing y optimizacion en la primera invocación.",

        "Segundo, la naturaleza del problema: al igual que NumPy, la "
        "búsqueda de patrones no se beneficia de la vectorización sin "
        "perder los saltos BMH. La versión JAX implementada usa "
        "correlación por vmap sobre posiciones iniciales, que es menos "
        "eficiente que el sliding_window_view de NumPy porque recompila "
        "por tamaño de bloque y mantiene estructuras intermedias.",

        "Sin embargo, JAX consumió menos energía que NumPy en el "
        "escenario B (0.011 vs 0.018 Wh), sugiriendo que su JIT reduce "
        "el trabajo de despacho aunque el tiempo total sea mayor. Este "
        "es un punto interesante: el compilador XLA optimiza el grafo "
        "de operaciones fusionando kernels, lo que reduce el número de "
        "llamadas al runtime aunque no mejore el tiempo total. Con GPU "
        "NVIDIA el cuadro cambiaría radicalmente: la correlación se "
        "mapearía a operaciones tensoriales masivas y el speedup podria "
        "ser órdenes de magnitud mayor, como reportan Alsubeihi et al. "
        "[8] con 300x en ecuaciones de transporte. Queda como trabajo "
        "futuro re-evaluar JAX con backend GPU.",
    ]:
        story.append(Paragraph(p, styles["Body"]))

    story.append(Paragraph("C. Ray: overhead de IPC y como mitigarlo", styles["H2"]))
    for p in [
        "Ray/multiprocessing obtuvo 6.18x (A) y 12.16x (B), "
        "posicionándose como la tercera técnica más rápida después de "
        "Cython+OpenMP y Cython secuencial. Lograr este resultado "
        "requirió tres optimizaciones clave que merecen discusión "
        "detallada, porque la implementación naif era peor que Python "
        "puro (0.26x).",

        "Optimizacion 1 - Memoria compartida zero-copy: la implementación "
        "naif pasaba los 100MB completos del texto a cada worker via "
        "pickle, resultando en 4x100=400MB de serialización + IPC por "
        "corrida. Este overhead dominaba completamente el tiempo útil "
        "de búsqueda (~5ms por chunk) y explicaba los 3.2s medidos. Al "
        "depositar el texto una sola vez en SharedMemory (Windows, via "
        "multiprocessing.shared_memory.SharedMemory) o en el object "
        "store de Ray (ray.put, Linux/Docker), cada worker mapea su "
        "porción sin copia, reduciendo el overhead de IPC de O(n) a O(1) "
        "por worker. Esta técnica es equivalente al zero-copy de Ray "
        "descrito por Moritz et al. [6].",

        "Optimizacion 2 - Pool persistente: en Windows, multiprocessing "
        "usa spawn (no fork) como método de inicio de procesos. Cada "
        "nuevo worker re-importa el intérprete Python + todas las "
        "librerías (numpy, jax, cython) + la extensión search_bmh "
        "compilada, con un costo fijo de aproximadamente 600ms por "
        "worker, es decir ~2.4s para 4 workers. Al pre-crear el Pool en "
        "una fase de warm-up fuera del cronómetro y reutilizarlo entre "
        "llamadas, este costo se paga una sola vez. En Linux, donde fork "
        "esta disponible, este problema no existe porque los workers "
        "heredan el espacio de memoria del padre.",

        "Optimizacion 3 - Slice en el padre + Cython en el worker: cada "
        "worker recibe solo su chunk de 25MB (no el texto completo) y "
        "ejecuta la versión Cython secuencial compilada a C. Esto "
        "combina la velocidad de C con el paralelismo de procesos, "
        "siguiendo el patrón del taller de Luis Veas (INFO335 HPC): "
        "@ray.remote(num_cpus=1) + futuros = [tarea.remote(...)] + "
        "ray.get(futuros), con la adaptacion de ray.put para compartir "
        "el texto grande.",

        "Aun con estas optimizaciones, Ray es 5-8x más lento que "
        "Cython+OpenMP. La razón fundamental es que OpenMP paraleliza "
        "dentro del mismo proceso (threads ligeros del kernel, memoria "
        "compartida sin IPC, sin serialización), mientras que "
        "Ray/multiprocessing orquesta procesos separados con despacho "
        "de tareas, pickle de argumentos pequeños y sincronización via "
        "pipes. La ventaja teórica de Ray es su escalabilidad "
        "multi-nodo: en un clúster de N máquinas, Ray distribuiría los "
        "chunks entre nodos sin cambios de código, mientras que OpenMP "
        "esta limitado a un solo nodo. Para este benchmark single-node, "
        "OpenMP domina; para un escenario distribuido real con datos "
        "ya particionados en múltiples nodos, Ray sería la opción "
        "adecuada. El ejercicio deja claro que la elección de técnica "
        "debe considerar la topología de ejecución, no solo el "
        "algoritmo.",
    ]:
        story.append(Paragraph(p, styles["Body"]))

    story.append(Paragraph("D. Por que Cython+OpenMP es el ganador", styles["H2"]))
    for p in [
        "Cython+OpenMP combina cuatro ventajas que lo hacen óptimo para "
        "esta carga de trabajo single-node. Primero, tipado estático y "
        "compilación a C: elimina el overhead del intérprete Python "
        "(dispatch, type checking, boxing/unboxing) y permite "
        "optimizaciones del compilador GCC/MSVC. Segundo, preservación "
        "de la tabla de saltos BMH: a diferencia de NumPy/JAX, la "
        "versión Cython mantiene la heurística original, reduciendo el "
        "número de comparaciones de O(n) a O(n/m) en caso promedio. "
        "Tercero, paralelismo de memoria compartida: OpenMP divide el "
        "texto entre 4 threads del mismo proceso via prange, sin "
        "overhead de IPC ni serialización. Cuarto, nogil: libera el "
        "Global Interpreter Lock de Python, permitiendo paralelismo "
        "real de threads en C.",

        "El consumo energético mínimo (~0.0066 Wh) se debe a que "
        "termina en ~10ms: el CPU apenas tiene tiempo de consumir "
        "energía antes de que el trabajo termine. Esto refuerza la idea "
        "de que en HPC la optimizacion del tiempo tambien es "
        "optimizacion de la energía: menos tiempo activo implica menos "
        "joules disipados, incluso si la potencia instantánea es mayor "
        "por usar más cores. La ley de Amdahl aplica tambien a la "
        "energía: la parte paralela consume más potencia pero por menos "
        "tiempo, resultando en menor energía total.",
    ]:
        story.append(Paragraph(p, styles["Body"]))

    story.append(Paragraph("E. Limitaciones de la medición de energía", styles["H2"]))
    for p in [
        "Codecarbon en Windows + CPU AMD no puede usar Intel RAPL [13], "
        "por lo que estima el consumo a partir del TDP nominal del CPU "
        "y la carga reportada por el sistema operativo. Esto da valores "
        "estimados (del orden de 10^-5 kWh por técnica), no mediciones "
        "físicas directas. Fischer [16] valido codecarbon frente a "
        "wattímetros externos encontrando correlación pero con margen de "
        "error del 20-40% dependiendo del perfil de carga.",

        "Para mediciones precisas sería necesario: (a) correr dentro del "
        "contenedor Docker Linux con pyJoules y un CPU Intel que soporte "
        "RAPL por dominio (core, uncore, DRAM); (b) o usar un wattímetro "
        "físico en el host midiendo el consumo de la wall outlet. Aun "
        "con esta limitación, las mediciones son útiles para comparar "
        "relativas entre técnicas, que es el objetivo del benchmark: lo "
        "que importa es que Cython+OpenMP consume ~4x menos energía que "
        "NumPy, no el valor absoluto. La tendencia (energía sigue al "
        "tiempo) es robusta independientemente del método de estimación.",
    ]:
        story.append(Paragraph(p, styles["Body"]))

    story.append(Paragraph("F. Reproducibilidad y Docker", styles["H2"]))
    for p in [
        "Un hallazgo metodológico importante: la extensión Cython "
        "compilada (.pyd en Windows, .so en Linux) no es portable entre "
        "sistemas operativos ni entre versiones de CPython. El .pyd "
        "compilado para CPython 3.14 en Windows no funciona en el "
        "contenedor Linux con CPython 3.11. Esto hace que Docker no sea "
        "un nice-to-have sino un requisito para reproducibilidad: el "
        "contenedor garantiza que la extensión se compile dentro del "
        "entorno objetivo con el compilador y flags correctos.",

        "El setup.py multiplataforma desarrollado detecta sys.platform "
        "y usa /openmp (MSVC) o -fopenmp (GCC) automáticamente, pero "
        "sin Docker un revisor tendría que instalar Cython, GCC/MSVC, "
        "numpy headers y compilar manualmente. El contenedor encapsula "
        "todo: el Dockerfile multi-stage instala build-essential + "
        "libgomp1, compila la extensión en build time y descarga el "
        "dataset de pi, produciendo una imagen que se ejecuta con un "
        "solo docker run. Los escenarios tar (auditoría del filesystem), "
        "image (ejecución directa) y save/load (portabilidad sin "
        "registry) cubren los casos de uso pedidos en trabajo.md y "
        "siguen las buenas prácticas de Boettiger [17].",

        "Una observación adicional: dentro del contenedor Docker Linux "
        "con Python 3.11, Ray si tiene wheels publicados, por lo que el "
        "fallback multiprocessing no se activa y se usa Ray nativo con "
        "object store. Esto permite comparar el mismo benchmark con "
        "Ray real vs. el fallback de Windows, una validación cruzada "
        "que enriquece el análisis.",
    ]:
        story.append(Paragraph(p, styles["Body"]))

    story.append(Paragraph("G. Validez externa y generalización", styles["H2"]))
    for p in [
        "Los resultados de este benchmark son específicos para búsqueda "
        "exacta de patrones con BMH sobre un texto numérico de 100M. La "
        "generalización a otros problemas CPU-bound debe hacerse con "
        "cuidado. Para cargas independientes de datos (aritmética "
        "matricial, convoluciones, Monte Carlo) se espera que NumPy y "
        "JAX se desempeñen mucho mejor, como muestra Alsubeihi et al. "
        "[8] con 300x de JAX sobre NumPy en ecuaciones de transporte.",

        "Para cargas distribuidas en múltiples nodos, Ray superaría a "
        "OpenMP porque este último no escala más alla de un solo nodo. "
        "Para cargas GPU-aceleradas, JAX con backend GPU sería la opción "
        "natural, mientras que Cython+OpenMP no aprovecha GPU. La "
        "lección es que no existe una técnica universalmente mejor; la "
        "elección depende de la estructura del algoritmo (dependiente "
        "vs. independiente de datos), la topología de ejecución "
        "(single-node vs. multi-nodo) y el hardware disponible (CPU vs. "
        "GPU vs. TPU). Este benchmark aporta evidencia para el caso "
        "single-node + CPU + algoritmo dependiente de datos, un caso "
        "común en bioinformática y procesamiento de logs.",
    ]:
        story.append(Paragraph(p, styles["Body"]))

    # VI. Conclusiones
    story.append(Paragraph("VI. Conclusiones", styles["H1"]))
    for p in [
        "(1) Cython+OpenMP es la técnica optima single-node, con speedup "
        "49x-106x y el menor consumo energético (~0.0066 Wh). (2) "
        "Ray/multiprocessing con memoria compartida logra 6x-12x con "
        "consumo cercano a Cython (0.0070-0.0073 Wh), validando que "
        "zero-copy y Pool persistente son esenciales; su valor real esta "
        "en escalabilidad multi-nodo. (3) La vectorización (NumPy, JAX) "
        "no es adecuada para búsqueda de patrones porque la heurística "
        "de saltos de BMH es dependiente de datos y no vectorizable sin "
        "perder su ventaja sublineal. (4) JAX en CPU tiene overhead que "
        "lo hace suboptimo sin GPU (trabajo futuro). (5) La energía sigue "
        "al tiempo: las técnicas más rapidas son las más eficientes. (6) "
        "Docker garantiza reproducibilidad con setup.py adaptativo y "
        "escenarios tar/image/save/load.",

        "Como trabajo futuro: re-evaluar JAX con GPU NVIDIA; usar Ray en "
        "clúster multi-nodo real; medir energía con RAPL en servidor "
        "Intel Linux; explorar variantes SIMD de BMH [12] vía intrínsecas "
        "en Cython.",
    ]:
        story.append(Paragraph(p, styles["Body"]))

    # Nota final: repositorio
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        "Código fuente, Dockerfile, gráficos y datos crudos disponibles en: "
        + REPO, styles["BodyNoIndent"]))

    # Referencias
    story.extend(refs(styles))

    doc.build(story)
    print(f"PDF generado: {OUT} ({os.path.getsize(OUT)/1024:.1f} KB)")


if __name__ == "__main__":
    build()