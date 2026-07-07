"""Genera la presentación PPT para exponer la Tarea 2 HPC.

Diseño: fondo blanco, prioridad a imágenes sobre texto, 10 slides
para una exposición de 8-10 minutos.
"""
import os
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

OUT = "presentacion_tarea2_hpc.pptx"
IMG = "resultados"

# Colores
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
DARK = RGBColor(0x1D, 0x35, 0x57)
BLUE = RGBColor(0x45, 0x7B, 0x9D)
RED = RGBColor(0xE6, 0x39, 0x46)
GREEN = RGBColor(0x2A, 0x9D, 0x8F)
GREY = RGBColor(0x33, 0x33, 0x33)
LIGHT_GREY = RGBColor(0xBB, 0xBB, 0xBB)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

W = prs.slide_width
H = prs.slide_height


def add_slide(prs, layout_idx=6):
    """6 = blank layout"""
    return prs.slides.add_slide(prs.slide_layouts[layout_idx])


def set_bg_white(slide):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = WHITE


def add_text(slide, text, left, top, width, height,
             font_size=18, color=DARK, bold=False, align=PP_ALIGN.LEFT,
             font_name="Calibri"):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.color.rgb = color
    p.font.bold = bold
    p.alignment = align
    p.font.name = font_name
    return txBox


def add_title_bar(slide, title_text):
    """Barra de título superior delgada."""
    add_text(slide, title_text, Inches(0.5), Inches(0.3),
             Inches(12), Inches(0.8),
             font_size=28, color=DARK, bold=True)


def add_subtitle(slide, text, top=Inches(1.1)):
    add_text(slide, text, Inches(0.5), top,
             Inches(12), Inches(0.5),
             font_size=16, color=BLUE, bold=False)


def add_image(slide, path, left, top, width=None, height=None):
    if os.path.exists(path):
        if width and height:
            return slide.shapes.add_picture(path, left, top, width=width, height=height)
        elif width:
            return slide.shapes.add_picture(path, left, top, width=width)
        elif height:
            return slide.shapes.add_picture(path, left, top, height=height)
        else:
            return slide.shapes.add_picture(path, left, top)
    return None


def add_footer(slide, text="Tarea 2 HPC — Carlos Ojeda"):
    add_text(slide, text, Inches(0.5), Inches(7.0),
             Inches(6), Inches(0.3),
             font_size=9, color=LIGHT_GREY)


# =========================================================================
# SLIDE 1: Portada
# =========================================================================
s = add_slide(prs)
set_bg_white(s)
add_text(s, "Benchmark HPC: Boyer-Moore-Horspool",
        Inches(1), Inches(1.5), Inches(11), Inches(1.2),
        font_size=40, color=DARK, bold=True, align=PP_ALIGN.CENTER)
add_text(s, "5 técnicas de alto rendimiento sobre 100M de decimales de π",
        Inches(1), Inches(2.8), Inches(11), Inches(0.6),
        font_size=20, color=BLUE, align=PP_ALIGN.CENTER)
add_text(s, "Carlos Ojeda",
        Inches(1), Inches(4.2), Inches(11), Inches(0.5),
        font_size=18, color=GREY, align=PP_ALIGN.CENTER)
add_text(s, "Magíster en Informática — Computación de Alto Rendimiento (HPC)",
        Inches(1), Inches(4.7), Inches(11), Inches(0.4),
        font_size=14, color=LIGHT_GREY, align=PP_ALIGN.CENTER)
add_text(s, "Julio 2026",
        Inches(1), Inches(5.2), Inches(11), Inches(0.4),
        font_size=14, color=LIGHT_GREY, align=PP_ALIGN.CENTER)
add_text(s, "github.com/carlos-ojeda01/tarea_02_hpc",
        Inches(1), Inches(6.2), Inches(11), Inches(0.4),
        font_size=12, color=BLUE, align=PP_ALIGN.CENTER)


# =========================================================================
# SLIDE 2: El problema
# =========================================================================
s = add_slide(prs)
set_bg_white(s)
add_title_bar(s, "El problema")
add_subtitle(s, "Buscar un patrón en 100 millones de decimales de π")

# Texto principal
add_text(s, "• Texto: 100,000,000 decimales de π (100 MB, archivo ASCII)",
        Inches(0.8), Inches(1.8), Inches(11), Inches(0.5),
        font_size=18, color=GREY)
add_text(s, "• Algoritmo: Boyer-Moore-Horspool (BMH) — búsqueda exacta",
        Inches(0.8), Inches(2.3), Inches(11), Inches(0.5),
        font_size=18, color=GREY)
add_text(s, "• Dos escenarios:",
        Inches(0.8), Inches(2.8), Inches(11), Inches(0.5),
        font_size=18, color=GREY)
add_text(s, "    A: patrón ENCONTRADO en posición 50M (garantizado)",
        Inches(1.2), Inches(3.2), Inches(11), Inches(0.5),
        font_size=16, color=GREEN)
add_text(s, "    B: patrón NO encontrado — peor caso (recorrer todo)",
        Inches(1.2), Inches(3.6), Inches(11), Inches(0.5),
        font_size=16, color=RED)
add_text(s, "• ¿Por qué π? Texto numérico, determinista, descargable,",
        Inches(0.8), Inches(4.3), Inches(11), Inches(0.5),
        font_size=18, color=GREY)
add_text(s, "  y suficientemente grande para que la elección de técnica importe",
        Inches(0.8), Inches(4.7), Inches(11), Inches(0.5),
        font_size=18, color=GREY)

add_text(s, "El patrón del escenario B se construye así:",
        Inches(0.8), Inches(5.5), Inches(11), Inches(0.5),
        font_size=16, color=BLUE, bold=True)
add_text(s, '"Carlos Ojeda" → ASCII → "6797114108111115327910610110097" (31 dígitos)',
        Inches(0.8), Inches(5.9), Inches(12), Inches(0.5),
        font_size=14, color=GREY)
add_footer(s)


# =========================================================================
# SLIDE 3: Algoritmo BMH (diagrama)
# =========================================================================
s = add_slide(prs)
set_bg_white(s)
add_title_bar(s, "Algoritmo Boyer-Moore-Horspool (BMH)")
# Imagen del diagrama
add_image(s, os.path.join(IMG, "bmh_diagrama.png"),
          Inches(0.5), Inches(1.2), width=Inches(12.3))
add_footer(s)


# =========================================================================
# SLIDE 4: Las 6 técnicas
# =========================================================================
s = add_slide(prs)
set_bg_white(s)
add_title_bar(s, "Las 6 técnicas evaluadas")

techniques = [
    ("1. Python puro", "Línea base interpretada", "—", GREY),
    ("2. NumPy", "Sliding-window vectorizado", "numpy", BLUE),
    ("3. Cython secuencial", "Compilación a C + tipado estático", "cython", GREEN),
    ("4. Cython + OpenMP", "Paralelismo de memoria compartida (4 threads)", "cython + openmp", GREEN),
    ("5. JAX", "Vectorización + JIT compilation", "jax", RED),
    ("6. Ray", "Paralelismo de tareas distribuido (4 chunks)", "ray", BLUE),
]

y = 1.4
for name, desc, lib, color in techniques:
    add_text(s, name, Inches(0.5), Inches(y), Inches(3.5), Inches(0.4),
             font_size=18, color=color, bold=True)
    add_text(s, desc, Inches(4.2), Inches(y), Inches(6), Inches(0.4),
             font_size=16, color=GREY)
    add_text(s, f"[{lib}]", Inches(10.5), Inches(y), Inches(2.5), Inches(0.4),
             font_size=14, color=LIGHT_GREY, font_name="Consolas")
    y += 0.7

# Nota
add_text(s, "Todas retornan el mismo resultado (verificación de corrección)",
        Inches(0.5), Inches(6.2), Inches(12), Inches(0.4),
        font_size=14, color=GREEN, bold=True)
add_footer(s)


# =========================================================================
# SLIDE 5: Escenarios experimentales + Docker
# =========================================================================
s = add_slide(prs)
set_bg_white(s)
add_title_bar(s, "Escenarios experimentales")

add_text(s, "Escenario A: Patrón encontrado",
        Inches(0.5), Inches(1.3), Inches(6), Inches(0.5),
        font_size=20, color=GREEN, bold=True)
add_text(s, "• 20 dígitos extraídos de π en posición 50,000,000",
        Inches(0.8), Inches(1.8), Inches(6), Inches(0.4),
        font_size=14, color=GREY)
add_text(s, "• Toda técnica debe retornar índice = 50000000",
        Inches(0.8), Inches(2.2), Inches(6), Inches(0.4),
        font_size=14, color=GREY)

add_text(s, "Escenario B: Patrón NO encontrado",
        Inches(0.5), Inches(2.8), Inches(6), Inches(0.5),
        font_size=20, color=RED, bold=True)
add_text(s, "• 31 dígitos derivados del nombre (ASCII)",
        Inches(0.8), Inches(3.3), Inches(6), Inches(0.4),
        font_size=14, color=GREY)
add_text(s, "• Peor caso: recorrer todo el texto y retornar -1",
        Inches(0.8), Inches(3.7), Inches(6), Inches(0.4),
        font_size=14, color=GREY)

add_text(s, "Empaquetamiento Docker",
        Inches(7), Inches(1.3), Inches(6), Inches(0.5),
        font_size=20, color=BLUE, bold=True)
add_text(s, "• Imagen multi-stage (Python 3.11 + GCC + OpenMP)",
        Inches(7.3), Inches(1.8), Inches(6), Inches(0.4),
        font_size=14, color=GREY)
add_text(s, "• Compila Cython dentro del contenedor (portable)",
        Inches(7.3), Inches(2.2), Inches(6), Inches(0.4),
        font_size=14, color=GREY)
add_text(s, "• Escenarios: image, tar, save/load",
        Inches(7.3), Inches(2.6), Inches(6), Inches(0.4),
        font_size=14, color=GREY)
add_text(s, "• Ray nativo en Docker (no fallback)",
        Inches(7.3), Inches(3.0), Inches(6), Inches(0.4),
        font_size=14, color=GREY)

add_text(s, "Energía: codecarbon (estimación por TDP + carga de CPU)",
        Inches(0.5), Inches(4.5), Inches(12), Inches(0.5),
        font_size=16, color=DARK, bold=True)

add_text(s, "Entorno: AMD Ryzen 5 8640HS · 6c/12t · 4 threads/chunks · JAX CPU",
        Inches(0.5), Inches(5.0), Inches(12), Inches(0.4),
        font_size=14, color=LIGHT_GREY)
add_footer(s)


# =========================================================================
# SLIDE 6: Resultados — Tiempo de ejecución
# =========================================================================
s = add_slide(prs)
set_bg_white(s)
add_title_bar(s, "Resultados: tiempo de ejecución")
add_image(s, os.path.join(IMG, "t2_tiempo_A.png"),
          Inches(0.3), Inches(1.2), width=Inches(6.3))
add_image(s, os.path.join(IMG, "t2_tiempo_B.png"),
          Inches(6.8), Inches(1.2), width=Inches(6.3))
add_text(s, "Escenario A: encontrado @ 50M",
        Inches(0.3), Inches(6.3), Inches(6), Inches(0.3),
        font_size=12, color=GREY, align=PP_ALIGN.CENTER)
add_text(s, "Escenario B: NO encontrado (peor caso)",
        Inches(6.8), Inches(6.3), Inches(6), Inches(0.3),
        font_size=12, color=GREY, align=PP_ALIGN.CENTER)
add_footer(s)


# =========================================================================
# SLIDE 7: Resultados — Speedup
# =========================================================================
s = add_slide(prs)
set_bg_white(s)
add_title_bar(s, "Resultados: speedup (escala log)")
add_image(s, os.path.join(IMG, "t2_speedup_combined.png"),
          Inches(1.5), Inches(1.2), width=Inches(10))
add_text(s, "Cython+OpenMP: 49× (A) / 106× (B) — el ganador",
        Inches(0.5), Inches(6.5), Inches(12), Inches(0.4),
        font_size=14, color=GREEN, bold=True, align=PP_ALIGN.CENTER)
add_footer(s)


# =========================================================================
# SLIDE 8: Resultados — Energía
# =========================================================================
s = add_slide(prs)
set_bg_white(s)
add_title_bar(s, "Resultados: consumo energético (codecarbon)")
add_image(s, os.path.join(IMG, "t2_energia_combined.png"),
          Inches(1.5), Inches(1.2), width=Inches(10))
add_text(s, "La energía sigue al tiempo: lo más rápido = lo más eficiente",
        Inches(0.5), Inches(6.5), Inches(12), Inches(0.4),
        font_size=14, color=DARK, bold=True, align=PP_ALIGN.CENTER)
add_footer(s)


# =========================================================================
# SLIDE 9: Discusión — hallazgos clave
# =========================================================================
s = add_slide(prs)
set_bg_white(s)
add_title_bar(s, "Hallazgos clave")

findings = [
    ("Cython+OpenMP es el ganador",
     "Compilación a C + OpenMP + preserva saltos BMH = 49×–106× y menor energía",
     GREEN),
    ("NumPy es MÁS LENTO que Python puro (0.50×)",
     "La heurística de saltos no es vectorizable. NumPy compara TODAS las ventanas",
     RED),
    ("JAX en CPU tiene overhead (2.12×)",
     "Diseñado para GPU. Sin GPU, el JIT + despacho XLA penaliza",
     RED),
    ("Ray logra 6×–12× con 3 optimizaciones",
     "SharedMemory zero-copy + Pool persistente + Cython en workers",
     BLUE),
    ("Ray es 5–8× más lento que OpenMP en single-node",
     "OpenMP: threads ligeros sin IPC. Ray: procesos separados. Pero Ray escala a multi-nodo",
     BLUE),
    ("Docker garantiza reproducibilidad",
     "El .pyd de Windows no sirve en Linux. Docker compila con GCC dentro del contenedor",
     DARK),
]

y = 1.3
for title, desc, color in findings:
    add_text(s, "▸ " + title, Inches(0.5), Inches(y), Inches(12), Inches(0.4),
             font_size=16, color=color, bold=True)
    add_text(s, "    " + desc, Inches(0.5), Inches(y + 0.4), Inches(12), Inches(0.35),
             font_size=13, color=GREY)
    y += 0.85

add_footer(s)


# =========================================================================
# SLIDE 10: Conclusiones + repo
# =========================================================================
s = add_slide(prs)
set_bg_white(s)
add_title_bar(s, "Conclusiones")

conclusions = [
    "Cython+OpenMP: óptimo single-node (49×–106× speedup, menor energía)",
    "Ray: 6×–12× con zero-copy + Pool persistente; escala a multi-nodo",
    "Vectorización (NumPy/JAX) no sirve para búsqueda de patrones",
    "JAX en CPU tiene overhead; con GPU sería distinto (trabajo futuro)",
    "La energía sigue al tiempo: optimizar tiempo = optimizar energía",
    "Docker: reproducibilidad garantizada con setup.py multiplataforma",
]

y = 1.4
for c in conclusions:
    add_text(s, "✓ " + c, Inches(0.8), Inches(y), Inches(11), Inches(0.4),
             font_size=16, color=GREY)
    y += 0.55

# Trabajo futuro
add_text(s, "Trabajo futuro:",
        Inches(0.8), Inches(5.0), Inches(11), Inches(0.4),
        font_size=16, color=DARK, bold=True)
add_text(s, "  → JAX con GPU NVIDIA  →  Ray multi-nodo  →  Energía con RAPL (Intel Linux)",
        Inches(0.8), Inches(5.4), Inches(11), Inches(0.4),
        font_size=14, color=BLUE)

# Repo
add_text(s, "Repositorio: github.com/carlos-ojeda01/tarea_02_hpc",
        Inches(0.8), Inches(6.2), Inches(11), Inches(0.4),
        font_size=14, color=BLUE, bold=True)
add_text(s, "Artículo IEEE: articulo_ieee.pdf (5 páginas, 18 referencias)",
        Inches(0.8), Inches(6.6), Inches(11), Inches(0.4),
        font_size=14, color=GREY)

prs.save(OUT)
print(f"Presentación generada: {OUT} ({os.path.getsize(OUT)/1024:.1f} KB)")
print(f"Slides: {len(prs.slides)}")