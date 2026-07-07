"""Genera un diagrama educativo del algoritmo Boyer-Moore-Horspool (BMH).

Diagrama limpio, fondo blanco, estilo flat, suitable para presentación.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.font_manager as fm

fig, ax = plt.subplots(figsize=(14, 7))
ax.set_xlim(0, 14)
ax.set_ylim(0, 7)
ax.axis("off")
fig.patch.set_facecolor("white")

# Colores
C_TEXT = "#e8743b"       # naranja para el texto
C_PATTERN = "#3b7dd8"     # azul para el patron
C_MATCH = "#2a9d8f"      # verde para match
C_MISMATCH = "#e63946"  # rojo para mismatch
C_ARROW = "#555555"
C_TABLE = "#f0f0f0"

# --- Texto (fila superior) ---
text_digits = list("314159265358979323846")
n_text = len(text_digits)
x_start_text = 1.0
cell_w = 0.55
y_text = 5.5

for i, d in enumerate(text_digits):
    x = x_start_text + i * cell_w
    color = C_MISMATCH if i == 3 else C_TEXT  # destacar el "bad character"
    weight = "bold" if i == 3 else "normal"
    ax.text(x + cell_w/2, y_text, d, fontsize=18, ha="center", va="center",
            color=color, fontweight=weight, family="monospace")
    # caja ligera alrededor
    rect = mpatches.FancyBboxPatch((x, y_text - 0.25), cell_w - 0.05, 0.5,
                                     boxstyle="round,pad=0.02",
                                     facecolor="white", edgecolor="#cccccc",
                                     linewidth=0.5)
    ax.add_patch(rect)

ax.text(x_start_text - 0.15, y_text, "Texto:", fontsize=12, ha="right",
        va="center", color="#333333", fontweight="bold")

# --- Patron (alineado abajo del texto, posicion 0) ---
pattern = list("1592")
m_pat = len(pattern)
y_pat = 4.5
x_start_pat = x_start_text  # alineado al inicio

for i, d in enumerate(pattern):
    x = x_start_pat + i * cell_w
    ax.text(x + cell_w/2, y_pat, d, fontsize=18, ha="center", va="center",
            color=C_PATTERN, fontweight="bold", family="monospace")
    rect = mpatches.FancyBboxPatch((x, y_pat - 0.25), cell_w - 0.05, 0.5,
                                     boxstyle="round,pad=0.02",
                                     facecolor="#e8f0fe", edgecolor=C_PATTERN,
                                     linewidth=1.2)
    ax.add_patch(rect)

ax.text(x_start_pat - 0.15, y_pat, "Patrón:", fontsize=12, ha="right",
        va="center", color=C_PATTERN, fontweight="bold")

# --- Flechas de comparacion derecha-a-izquierda ---
y_arrow = 5.1
for i in range(m_pat - 1, -1, -1):
    x = x_start_pat + i * cell_w + cell_w / 2
    # flecha vertical pequena
    ax.annotate("", xy=(x, y_arrow + 0.15), xytext=(x, y_arrow - 0.15),
                arrowprops=dict(arrowstyle="->", color=C_ARROW, lw=1.2))

# etiqueta "Comparar derecha a izquierda"
ax.annotate("Comparar →", xy=(x_start_pat + m_pat * cell_w + 0.1, y_arrow),
            fontsize=10, color=C_ARROW, va="center")

# --- Bad character highlight ---
bad_x = x_start_text + 3 * cell_w + cell_w / 2
ax.annotate("Bad character", xy=(bad_x, y_text - 0.35),
            xytext=(bad_x + 1.5, y_text - 0.9),
            fontsize=11, color=C_MISMATCH, fontweight="bold",
            arrowprops=dict(arrowstyle="->", color=C_MISMATCH, lw=1.5))

# --- Tabla de saltos (Bad Character Shift Table) ---
table_x = 9.5
table_y = 4.0
ax.text(table_x + 1.5, table_y + 1.5, "Tabla de Saltos", fontsize=13,
        ha="center", fontweight="bold", color="#333333")

# Header
ax.text(table_x + 0.5, table_y + 1.0, "Carácter", fontsize=10, ha="center",
        fontweight="bold", color="#333333")
ax.text(table_x + 1.8, table_y + 1.0, "Salto", fontsize=10, ha="center",
        fontweight="bold", color="#333333")

# Fila de cabecera
rect = mpatches.FancyBboxPatch((table_x, table_y + 0.75), 2.3, 0.4,
                                boxstyle="round,pad=0.02",
                                facecolor=C_TABLE, edgecolor="#999999", lw=0.8)
ax.add_patch(rect)
ax.text(table_x + 0.5, table_y + 0.95, "Carácter", fontsize=10, ha="center",
        fontweight="bold")
ax.text(table_x + 1.8, table_y + 0.95, "Salto", fontsize=10, ha="center",
        fontweight="bold")

# Filas de la tabla
rows = [("1", "3"), ("5", "2"), ("9", "1"), ("otros", "4")]
for i, (ch, shift) in enumerate(rows):
    y = table_y + 0.35 - i * 0.35
    rect = mpatches.FancyBboxPatch((table_x, y - 0.12), 2.3, 0.3,
                                    boxstyle="round,pad=0.02",
                                    facecolor="white" if i % 2 == 0 else C_TABLE,
                                    edgecolor="#cccccc", lw=0.5)
    ax.add_patch(rect)
    ax.text(table_x + 0.5, y + 0.03, ch, fontsize=11, ha="center",
            family="monospace", color="#333333")
    ax.text(table_x + 1.8, y + 0.03, shift, fontsize=11, ha="center",
            family="monospace", color="#333333")

# --- Flecha de desplazamiento (shift) ---
y_shift = 3.5
ax.annotate("", xy=(x_start_pat + 3 * cell_w + cell_w / 2, y_shift),
                xytext=(x_start_pat + cell_w / 2, y_shift),
            arrowprops=dict(arrowstyle="->", color=C_MATCH, lw=2.5,
                             connectionstyle="arc3,rad=-0.2"))
ax.text(x_start_pat + 1.5 * cell_w, y_shift - 0.4,
        "Desplazar patrón por salto = 3",
        fontsize=11, ha="center", color=C_MATCH, fontweight="bold")

# --- Patron despues del shift (fantasma) ---
y_pat2 = 3.0
x_start_pat2 = x_start_pat + 3 * cell_w
for i, d in enumerate(pattern):
    x = x_start_pat2 + i * cell_w
    ax.text(x + cell_w/2, y_pat2, d, fontsize=14, ha="center", va="center",
            color=C_PATTERN, fontweight="bold", alpha=0.3, family="monospace")
    rect = mpatches.FancyBboxPatch((x, y_pat2 - 0.22), cell_w - 0.05, 0.44,
                                     boxstyle="round,pad=0.02",
                                     facecolor="#e8f0fe", edgecolor=C_PATTERN,
                                     linewidth=0.8, alpha=0.4)
    ax.add_patch(rect)

# --- Titulo ---
ax.text(7, 6.5, "Algoritmo Boyer-Moore-Horspool (BMH)",
        fontsize=16, ha="center", fontweight="bold", color="#1d3557")

# --- Pasos abajo ---
steps = [
    "1. Comparar el patrón de derecha a izquierda contra el texto",
    "2. Si hay mismatch en el último carácter, buscarlo en la tabla de saltos",
    "3. Desplazar el patrón según el salto calculado",
    "4. Repetir hasta encontrar el patrón o llegar al final",
]
for i, s in enumerate(steps):
    ax.text(1, 2.2 - i * 0.35, s, fontsize=10, color="#333333", family="sans-serif")

plt.tight_layout()
fig.savefig("resultados/bmh_diagrama.png", dpi=200, bbox_inches="tight",
            facecolor="white")
plt.close(fig)
print("Diagrama BMH generado: resultados/bmh_diagrama.png")