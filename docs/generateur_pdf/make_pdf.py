"""Génère un PDF d'explication par partie, dans le dossier de chaque partie.
Lancer depuis la racine du projet (il faut reportlab : pip install reportlab) :
    python docs/generateur_pdf/make_pdf.py            # les 4 PDF
    python docs/generateur_pdf/make_pdf.py 3 5        # seulement les parties 3 et 5
Les chiffres et les extraits de code sont lus dans le package : les PDF suivent toujours le code."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, REPO)
os.chdir(REPO)

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from bigdata_sim import load_database, load_cost_params
from bigdata_sim import model, costs, operators, aggregates, global_cost, planner, strategy

from pdf_lib import S, story, ACCENT, MUTED
import partie2
import partie3
import partie4
import partie5

PARTS = {"2": partie2, "3": partie3, "4": partie4, "5": partie5}

ctx = dict(
    dbs={i: load_database(f"data/schema/db{i}.json", "data/stats.json") for i in range(1, 6)},
    params=load_cost_params("data/cost_params.json"),
    model=model, costs=costs, ops=operators, agg=aggregates, gc=global_cost, planner=planner,
    strategy=strategy, load_database=load_database,
)


def build_pdf(part):
    story.clear()
    story.append(Spacer(1, 1.2 * cm))
    story.append(Paragraph(part.TITLE, S["title"]))
    story.append(Paragraph("Big Data Structure — " + part.SUBTITLE, S["subtitle"]))
    part.build(ctx)

    def on_page(canv, doc):
        canv.saveState()
        canv.setFont("Body", 8.5)
        canv.setFillColor(MUTED)
        canv.drawString(2.3 * cm, 1.2 * cm, "Big Data Structure — " + part.TITLE)
        canv.drawRightString(A4[0] - 2.3 * cm, 1.2 * cm, f"{doc.page}")
        canv.setStrokeColor(ACCENT)
        canv.setLineWidth(2)
        canv.line(2.3 * cm, A4[1] - 1.3 * cm, A4[0] - 2.3 * cm, A4[1] - 1.3 * cm)
        canv.restoreState()

    doc = SimpleDocTemplate(part.OUTPUT, pagesize=A4, leftMargin=2.3 * cm, rightMargin=2.3 * cm,
                            topMargin=2.0 * cm, bottomMargin=2.0 * cm, title=part.TITLE, author="TD1_BigData")
    doc.build(list(story), onFirstPage=on_page, onLaterPages=on_page)
    print("PDF écrit :", part.OUTPUT)


if __name__ == "__main__":
    for key in (sys.argv[1:] or PARTS):
        build_pdf(PARTS[key])
