"""
gzl.py — Import der LfL-Gesamtzuchtwertliste (GZL) und Bullensuche.

Die LfL Bayern veröffentlicht die GZL als ZIP mit einer Excel-Datei je Rasse
(GZL-Fleckvieh.xlsx, GZL-Braunvieh.xlsx, …). Die Spalten sind je Rasse leicht
unterschiedlich angeordnet, deshalb wird über die Überschriften gelesen.
Die Datei selbst kommt nicht ins Repo; der Nutzer lädt sie in der App hoch.
"""

import io
import json
import os
import re
import zipfile
from datetime import date

import database as db

# Hauptzuchtwerte, die angezeigt werden (Bedeutung gesichert).
# Die Sicherheit (in %) steht jeweils in der Spalte rechts daneben.
HAUPTWERTE = [("GZW", "Gesamtzuchtwert"), ("MW", "Milchwert"),
              ("FW", "Fleischwert"), ("FIT", "Fitnesswert")]

_MAX_ENTPACKT = 200 * 1024 * 1024      # Schutz vor übergroßen ZIP-Inhalten
_NR = re.compile(r"\b(\d{12,15})\b")   # Bullennummer, z. B. 276000960664517


def _rasse_aus_dateiname(name):
    base = os.path.splitext(os.path.basename(name))[0]
    base = re.sub(r"#U([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), base)  # ZIP-Umlaute
    return re.sub(r"^GZL[-_ ]*", "", base, flags=re.I).strip() or base


def _text(v):
    return str(v).strip() if v is not None else ""


def _nr(v):
    if v is None or v == "":
        return None
    if isinstance(v, float):
        v = int(v)
    s = str(v).strip()
    return s if s.isdigit() else None


def _int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


def _lies_blatt(datei, rasse):
    import openpyxl
    wb = openpyxl.load_workbook(datei, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    zeilen = ws.iter_rows(values_only=True)
    kopf = [_text(h) for h in next(zeilen)]
    ix = {h: i for i, h in enumerate(kopf) if h}
    pflicht = ("Nummer", "Name")
    if not all(p in ix for p in pflicht):
        raise ValueError(f"{rasse}: Spalten Nummer/Name nicht gefunden — keine GZL-Datei?")
    rasse_sp = ix.get("Rasse", ix.get("R."))

    def wert(zeile, h, versatz=0):
        i = ix.get(h)
        return zeile[i + versatz] if i is not None and i + versatz < len(zeile) else None

    for z in zeilen:
        nr = _nr(wert(z, "Nummer"))
        if not nr:
            continue
        daten = {}
        for h, i in ix.items():
            if i < len(z) and z[i] not in (None, "") and _text(z[i]):
                daten[h] = z[i] if isinstance(z[i], (int, float)) else _text(z[i])
        for h, _ in HAUPTWERTE:
            s = _int(wert(z, h, 1))
            if s is not None:
                daten[f"{h}_S"] = s
        yield {
            "nummer": nr,
            "name": _text(wert(z, "Name")),
            "rasse": rasse,
            "rasse_code": _text(z[rasse_sp]) if rasse_sp is not None and rasse_sp < len(z) else "",
            "vater_nr": _nr(wert(z, "V-Nummer")),
            "vater_name": _text(wert(z, "V-Name")),
            "mv_nr": _nr(wert(z, "MV-Nummer")),
            "mv_name": _text(wert(z, "MV-Name")),
            "gzw": _int(wert(z, "GZW")),
            "mw": _int(wert(z, "MW")),
            "fw": _int(wert(z, "FW")),
            "fit": _int(wert(z, "FIT")),
            "daten": json.dumps(daten, ensure_ascii=False),
        }


def importieren(dateiname, inhalt):
    """Liest ein GZL-ZIP oder einzelne GZL-Excel-Dateien ein.
    Rückgabe: {"je_rasse": {rasse: anzahl}, "gesamt": n, "stand": "MM/JJJJ"}."""
    dateien = []   # (rasse, BytesIO)
    stand = None
    if dateiname.lower().endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(inhalt)) as zf:
            infos = [i for i in zf.infolist() if i.filename.lower().endswith(".xlsx")
                     and not os.path.basename(i.filename).startswith(("~", "."))]
            if not infos:
                raise ValueError("Im ZIP ist keine Excel-Datei (.xlsx).")
            if sum(i.file_size for i in infos) > _MAX_ENTPACKT:
                raise ValueError("Das ZIP ist entpackt ungewöhnlich groß — abgebrochen.")
            for i in infos:
                dateien.append((_rasse_aus_dateiname(i.filename), io.BytesIO(zf.read(i))))
                d = date(*i.date_time[:3])
                stand = max(stand, d) if stand else d
    elif dateiname.lower().endswith(".xlsx"):
        dateien.append((_rasse_aus_dateiname(dateiname), io.BytesIO(inhalt)))
    else:
        raise ValueError("Bitte die ZIP-Datei der LfL oder eine GZL-Excel-Datei (.xlsx) hochladen.")

    bullen, je_rasse = [], {}
    for rasse, datei in dateien:
        liste = list(_lies_blatt(datei, rasse))
        je_rasse[rasse] = len(liste)
        bullen += liste
    if not bullen:
        raise ValueError("Keine Bullen gefunden.")
    stand_txt = (stand or date.today()).strftime("%m/%Y")
    db.bullen_speichern(bullen, stand_txt, je_rasse)
    db.besamungs_notizen_uebernehmen()
    return {"je_rasse": je_rasse, "gesamt": len(bullen), "stand": stand_txt}


def nummer_aus_text(text):
    m = _NR.search(text or "")
    return m.group(1) if m else None


def aufloesen(eingabe):
    """Freie Eingabe (Name, Nummer oder 'NAME — Rasse — Nummer') → (nummer, name).
    Ist der Bulle eindeutig in der Liste, wird er verknüpft; sonst bleibt der Name als Text."""
    eingabe = (eingabe or "").strip()
    if not eingabe:
        return None, None
    nr = nummer_aus_text(eingabe)
    if nr:
        b = db.get_bulle(nr)
        return nr, (b["name"] if b else re.sub(r"\s*—.*$", "", eingabe).strip() or None)
    treffer = db.bullen_nach_name(eingabe)
    if len(treffer) == 1:
        return treffer[0]["nummer"], treffer[0]["name"]
    return None, eingabe


def vaterlinie(nummer, max_tiefe=12):
    """Vaterlinie eines Bullen, so weit sie in der Liste steht: [bulle, vater, großvater, …]."""
    linie, gesehen = [], set()
    while nummer and nummer not in gesehen and len(linie) < max_tiefe:
        gesehen.add(nummer)
        b = db.get_bulle(nummer)
        if not b:
            break
        linie.append(b)
        nummer = b.get("vater_nr")
    return linie
