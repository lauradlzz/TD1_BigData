"""Styles et fonctions de mise en page communes aux PDF d'explication."""
import inspect
import math
import textwrap

from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, Paragraph, Preformatted, Spacer, Table, TableStyle

# Polices Windows (Calibri pour le texte, Consolas pour le code)
F = "C:/Windows/Fonts/"
pdfmetrics.registerFont(TTFont("Body", F + "calibri.ttf"))
pdfmetrics.registerFont(TTFont("Body-B", F + "calibrib.ttf"))
pdfmetrics.registerFont(TTFont("Body-I", F + "calibrii.ttf"))
pdfmetrics.registerFont(TTFont("Body-BI", F + "calibriz.ttf"))
pdfmetrics.registerFont(TTFont("Mono", F + "consola.ttf"))
pdfmetrics.registerFont(TTFont("Mono-B", F + "consolab.ttf"))
registerFontFamily("Body", normal="Body", bold="Body-B", italic="Body-I", boldItalic="Body-BI")
registerFontFamily("Mono", normal="Mono", bold="Mono-B", italic="Mono", boldItalic="Mono-B")

ACCENT = colors.HexColor("#B0124F")
INK = colors.HexColor("#1F2328")
MUTED = colors.HexColor("#5A6270")
CODE_BG = colors.HexColor("#F5F6F8")
CALC_BG = colors.HexColor("#F2F7F3")
RULE = colors.HexColor("#D7DBE0")
HEAD_BG = colors.HexColor("#F3E3EA")
WIDTH = 16.4 * cm

S = {
    "title": ParagraphStyle("title", fontName="Body-B", fontSize=24, leading=29, textColor=INK, spaceAfter=6),
    "subtitle": ParagraphStyle("subtitle", fontName="Body", fontSize=13, leading=17, textColor=MUTED,
                               spaceAfter=18),
    "h1": ParagraphStyle("h1", fontName="Body-B", fontSize=17, leading=21, textColor=ACCENT,
                         spaceBefore=16, spaceAfter=8, keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="Body-B", fontSize=13, leading=17, textColor=INK,
                         spaceBefore=10, spaceAfter=5, keepWithNext=1),
    "h3": ParagraphStyle("h3", fontName="Body-B", fontSize=11.5, leading=15, textColor=ACCENT,
                         spaceBefore=10, spaceAfter=4, keepWithNext=1),
    "p": ParagraphStyle("p", fontName="Body", fontSize=10.5, leading=14.5, textColor=INK, spaceAfter=6),
    "bullet": ParagraphStyle("bullet", fontName="Body", fontSize=10.5, leading=14.5, textColor=INK,
                             leftIndent=14, bulletIndent=4, spaceAfter=2),
    "cell": ParagraphStyle("cell", fontName="Body", fontSize=9.5, leading=12, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Body-B", fontSize=9.5, leading=12, textColor=INK),
    "small": ParagraphStyle("small", fontName="Body", fontSize=8.8, leading=11, textColor=INK),
    "smallb": ParagraphStyle("smallb", fontName="Body-B", fontSize=8.8, leading=11, textColor=INK),
    "code": ParagraphStyle("code", fontName="Mono", fontSize=8.3, leading=10.6, textColor=INK),
    "caption": ParagraphStyle("caption", fontName="Body-I", fontSize=9, leading=12, textColor=MUTED,
                              alignment=TA_CENTER, spaceAfter=8),
    "note": ParagraphStyle("note", fontName="Body", fontSize=10, leading=13.5, textColor=INK),
    "quote": ParagraphStyle("quote", fontName="Body-I", fontSize=10, leading=13.5, textColor=INK),
}

# Contenu du PDF en cours (vidé avant chaque PDF par make_pdf.py)
story = []


def h1(t): story.append(Paragraph(t, S["h1"]))
def h2(t): story.append(Paragraph(t, S["h2"]))
def h3(t): story.append(Paragraph(t, S["h3"]))
def p(t): story.append(Paragraph(t, S["p"]))


def bullets(items):
    for it in items:
        story.append(Paragraph(it, S["bullet"], bulletText="•"))
    story.append(Spacer(1, 4))


def c(t):
    """Code dans une phrase."""
    return f'<font name="Mono" size="9">{t}</font>'


def code_flowable(text, bg=CODE_BG):
    # Une ligne par rangée : le bloc peut se couper entre deux pages
    lines = text.rstrip("\n").split("\n")
    # Police réduite si une ligne est trop longue pour la largeur de la page (~98 caractères en 8,3 pt)
    longest = max(len(l) for l in lines)
    style = S["code"]
    if longest > 98:
        size = 8.3 * 98 / longest
        style = ParagraphStyle("code_small", parent=S["code"], fontSize=size, leading=size * 1.28)
    rows = [[Preformatted(l, style) if l.strip() else Spacer(1, style.leading)] for l in lines]
    t = Table(rows, colWidths=[WIDTH])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.5, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, 0), 6), ("BOTTOMPADDING", (0, -1), (-1, -1), 6),
    ]))
    return t


def code(text, bg=CODE_BG):
    story.append(code_flowable(text, bg))
    story.append(Spacer(1, 8))


def src(obj):
    """Code source d'une fonction du package (toujours à jour avec le code)."""
    return textwrap.dedent(inspect.getsource(obj))


def table_flowable(rows, widths, align_right=(), bold_last=False, small=False):
    st_n, st_b = (S["small"], S["smallb"]) if small else (S["cell"], S["cellb"])
    data = []
    for i, r in enumerate(rows):
        st = st_b if i == 0 or (bold_last and i == len(rows) - 1) else st_n
        row = []
        for j, x in enumerate(r):
            style = ParagraphStyle("r", parent=st, alignment=2) if j in align_right else st
            row.append(Paragraph(str(x), style))
        data.append(row)
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), HEAD_BG),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, ACCENT),
        ("LINEBELOW", (0, 1), (-1, -1), 0.3, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]
    if bold_last:
        style.append(("LINEABOVE", (0, -1), (-1, -1), 0.8, INK))
    t.setStyle(TableStyle(style))
    return t


def table(rows, widths, align_right=(), bold_last=False, small=False):
    story.append(table_flowable(rows, widths, align_right, bold_last, small))
    story.append(Spacer(1, 10))


def _box_text(text, bg, bar, style):
    t = Table([[Paragraph(text, style)]], colWidths=[WIDTH])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LINEBEFORE", (0, 0), (0, -1), 3, bar),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(t)
    story.append(Spacer(1, 10))


def note(text):
    """Encadré d'explication ou de mise en garde."""
    _box_text(text, colors.HexColor("#FBF1F5"), ACCENT, S["note"])


def quote(text):
    """Citation du sujet."""
    _box_text(text, colors.HexColor("#F1F4F8"), colors.HexColor("#5A7BA8"), S["quote"])


def qa_list(pairs):
    """Questions probables à l'oral, avec la réponse en gris."""
    for q, a in pairs:
        story.append(KeepTogether([
            Paragraph("<b>" + q + "</b>", S["p"]),
            Paragraph(a, ParagraphStyle("a", parent=S["p"], leftIndent=12, textColor=MUTED)),
        ]))


# ---------- Formatage des nombres ----------

def fmt(n, d=0):
    return f"{n:,.{d}f}".replace(",", " ").replace(".", ",")


def num(x):
    """Nombre lisible en texte brut (blocs de calcul)."""
    if x == 0:
        return "0"
    if abs(x - round(x)) < 1e-9 * max(1, abs(x)) and abs(x) >= 1:
        return fmt(round(x))
    if abs(x) >= 1:
        return fmt(x, 2).rstrip("0").rstrip(",")
    if abs(x) >= 0.01:
        return fmt(x, 4).rstrip("0").rstrip(",")
    return f"{x:.3e}".replace(".", ",")


def num_html(x):
    """Même chose, avec les puissances de 10 en exposant (paragraphes et tableaux)."""
    s = num(x)
    if "e" in s:
        mant, exp = s.split("e")
        return f"{mant}·10<super>{int(exp)}</super>"
    return s


# ---------- Schémas ----------

INP = colors.HexColor("#EEF1F5")
OBJ = colors.HexColor("#F3E3EA")
OUT = colors.HexColor("#E8F2EC")


def _box(d, x, y, bw, bh, title, sub, fill):
    d.add(Rect(x, y, bw, bh, rx=5, ry=5, fillColor=fill, strokeColor=INK, strokeWidth=0.7))
    d.add(String(x + bw / 2, y + bh - 15, title, fontName="Body-B", fontSize=10,
                 textAnchor="middle", fillColor=INK))
    for i, line in enumerate(sub):
        d.add(String(x + bw / 2, y + bh - 29 - i * 11, line, fontName="Body", fontSize=8.5,
                     textAnchor="middle", fillColor=MUTED))


def _arrow(d, x1, y1, x2, y2):
    d.add(Line(x1, y1, x2, y2, strokeColor=INK, strokeWidth=0.9))
    a = math.atan2(y2 - y1, x2 - x1)
    L = 6
    d.add(Polygon([x2, y2, x2 - L * math.cos(a - 0.4), y2 - L * math.sin(a - 0.4),
                   x2 - L * math.cos(a + 0.4), y2 - L * math.sin(a + 0.4)],
                  fillColor=INK, strokeColor=INK))


def flow_diagram(boxes, arrows, height, caption):
    """boxes : (x, y, largeur, hauteur, titre, sous-titres, couleur) en cm ; arrows : (x1, y1, x2, y2) en cm."""
    d = Drawing(WIDTH, height * cm)
    for x, y, w, h, title, sub, fill in boxes:
        _box(d, x * cm, y * cm, w * cm, h * cm, title, sub, fill)
    for x1, y1, x2, y2 in arrows:
        _arrow(d, x1 * cm, y1 * cm, x2 * cm, y2 * cm)
    story.append(d)
    story.append(Paragraph(caption, S["caption"]))
