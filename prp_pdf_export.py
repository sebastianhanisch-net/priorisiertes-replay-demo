"""PDF mit der gewählten Einstellung und den Tabellen (fpdf2, Kernschrift: nur Latin-1-Zeichen)."""

from fpdf import FPDF

import prp_constants as C
import prp_evaluation as E


def _text(pdf, inhalt):
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 6, inhalt, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)


def _tabelle(pdf, ueberschrift, zeilen):
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 7, ueberschrift, new_x="LMARGIN", new_y="NEXT")
    for i, zeile in enumerate(zeilen):
        pdf.set_font("Helvetica", "B" if i == 0 else "", 10)
        for wert in zeile:
            pdf.cell(45, 7, wert, border=1)
        pdf.ln()
    pdf.ln(3)


def build_pdf(daten: dict, lerner: str, L: int) -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "Was lohnt sich nochmal zu lernen?", new_x="LMARGIN", new_y="NEXT")
    _text(pdf, f"Gang mit lauter richtigen Entscheidungen, Speicher vorab mit allen Folgen gefüllt. Gewählt: {L} Felder, "
               f"{'linearer Lerner' if lerner == 'linear' else 'kleines Netz'}.")
    _text(pdf, E.verdikt(daten, lerner, L)[1].replace("**", ""))
    for titel, art, teil in (("Linear: Lernschritte bis zur Schwelle (Median, 50 Läufe)", "linear", "tabelle"),
                             ("Netz, Lernrate 0,003 auf beiden Seiten", "netz", "tabelle"),
                             ("Netz, Lernrate je Seite abgestimmt", "netz", "abgestimmt")):
        zeilen = [("Felder", "gleichverteilt", "nach Fehlergröße", "Faktor")]
        for laenge in C.LAENGEN:
            v = E.vergleich(daten, art, laenge, teil)
            zeilen.append((str(laenge), E.tausender(v["gleich"]), E.tausender(v["prio"]), E.komma(v["faktor"], 2)))
        _tabelle(pdf, titel, zeilen)
    return bytes(pdf.output())
