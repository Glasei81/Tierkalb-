"""
backup.py — Datensicherung: erstellen, prüfen, einspielen, per Telegram verschicken.

Eine Sicherung ist eine gzip-komprimierte Kopie der SQLite-Datenbank.
- Erstellt mit der Sicherungs-Funktion von SQLite → in sich stimmig, auch im laufenden Betrieb.
- Ohne die LfL-Bullenliste (öffentlich, groß, jederzeit neu einlesbar).
- Nächtlich wird eine Kopie in data/sicherungen/ abgelegt (die letzten 14 bleiben).
  Von dort holt sie z. B. der hauspi über Tailscale ab (sicherung-abholen.sh).
- Optional geht sie wöchentlich oder täglich als Datei in den Telegram-Chat des Betriebs.
"""

import gzip
import os
import re
import sqlite3
import tempfile
import zlib
from datetime import datetime

import database as db

SQLITE_KOPF = b"SQLite format 3\x00"
LOKAL_BEHALTEN = 14
_BETRIEBS_TABELLEN = ("config", "tierarten", "tiere", "ereignisse", "kosten", "erinnerungen")


def ordner():
    d = os.path.join(os.path.dirname(os.path.abspath(db.DATABASE_PATH)), "sicherungen")
    os.makedirs(d, exist_ok=True)
    return d


def _tabellen(con):
    return {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def _kopie(ziel_pfad):
    """Stimmige Kopie der laufenden Datenbank (SQLite-Backup-API)."""
    quelle = sqlite3.connect(db.DATABASE_PATH)
    ziel = sqlite3.connect(ziel_pfad)
    try:
        quelle.backup(ziel)
    finally:
        quelle.close()
        ziel.close()


def erstellen(farm_id=None):
    """Erstellt eine Sicherung. farm_id gesetzt → nur dieser Betrieb (für den Versand).
    Rückgabe: (gzip-Bytes, Dateiname)."""
    with tempfile.TemporaryDirectory() as tmp:
        pfad = os.path.join(tmp, "sicherung.db")
        _kopie(pfad)
        con = sqlite3.connect(pfad)
        tab = _tabellen(con)
        if "bullen" in tab:
            con.execute("DELETE FROM bullen")
        if "meta" in tab:
            con.execute("DELETE FROM meta WHERE key LIKE 'gzl_%'")
        else:
            con.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
        if farm_id:
            for t in _BETRIEBS_TABELLEN:
                if t in tab:
                    con.execute(f"DELETE FROM {t} WHERE farm_id != ?", (farm_id,))
            con.execute("DELETE FROM farms WHERE id != ?", (farm_id,))
        con.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('sicherung_erstellt', ?)",
                    (datetime.now().isoformat(timespec="minutes"),))
        con.commit()
        con.execute("VACUUM")
        con.close()
        with open(pfad, "rb") as f:
            daten = gzip.compress(f.read(), compresslevel=9)
    stempel = datetime.now().strftime("%Y-%m-%d_%H%M")
    if farm_id:
        farm = db.get_farm(farm_id) or {}
        name = re.sub(r"[^A-Za-z0-9ÄÖÜäöüß_-]+", "-", farm.get("name") or "betrieb").strip("-")
        return daten, f"herdenpilot_{name}_{stempel}.db.gz"
    return daten, f"sicherung_{stempel}.db.gz"


def lokal_ablegen():
    """Nächtliche Sicherung in data/sicherungen/ (alle Betriebe), alte aufräumen."""
    daten, name = erstellen()
    pfad = os.path.join(ordner(), name)
    with open(pfad, "wb") as f:
        f.write(daten)
    alle = sorted(f for f in os.listdir(ordner()) if re.match(r"^sicherung_.*\.db\.gz$", f))
    for alt in alle[:-LOKAL_BEHALTEN]:
        os.remove(os.path.join(ordner(), alt))
    return pfad


def letzte_lokale():
    alle = sorted(f for f in os.listdir(ordner()) if re.match(r"^sicherung_.*\.db\.gz$", f))
    if not alle:
        return None
    pfad = os.path.join(ordner(), alle[-1])
    return {"name": alle[-1], "zeit": datetime.fromtimestamp(os.path.getmtime(pfad)),
            "groesse_kb": max(1, os.path.getsize(pfad) // 1024), "anzahl": len(alle)}


def _roh(blob):
    if blob[:2] == b"\x1f\x8b":
        try:
            blob = gzip.decompress(blob)
        except (OSError, EOFError, zlib.error):
            raise ValueError("Die Datei ist beschädigt oder unvollständig (abgebrochener Download?).")
    if not blob.startswith(SQLITE_KOPF):
        raise ValueError("Das ist keine HerdenPilot-Sicherung.")
    return blob


def pruefen(blob):
    """Prüft eine Sicherung und beschreibt den Inhalt. Wirft ValueError, wenn sie nicht passt."""
    roh = _roh(blob)
    with tempfile.TemporaryDirectory() as tmp:
        pfad = os.path.join(tmp, "pruefen.db")
        with open(pfad, "wb") as f:
            f.write(roh)
        try:
            con = sqlite3.connect(pfad)
            con.row_factory = sqlite3.Row
            tab = _tabellen(con)
            if not {"farms", "tiere", "ereignisse"} <= tab:
                raise ValueError("Das ist keine HerdenPilot-Sicherung.")
            if con.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValueError("Die Sicherung ist beschädigt.")
            info = {
                "betriebe": [r["name"] for r in con.execute("SELECT name FROM farms")],
                "tiere": con.execute("SELECT COUNT(*) FROM tiere WHERE status = 'Aktiv'").fetchone()[0],
                "ereignisse": con.execute("SELECT COUNT(*) FROM ereignisse").fetchone()[0],
                "letzter_eintrag": con.execute("SELECT MAX(datum) FROM ereignisse").fetchone()[0],
                "erstellt": None,
            }
            if "meta" in tab:
                r = con.execute("SELECT value FROM meta WHERE key = 'sicherung_erstellt'").fetchone()
                info["erstellt"] = r[0] if r else None
            con.close()
        except sqlite3.DatabaseError:
            raise ValueError("Die Sicherung ist beschädigt oder unvollständig.")
    return info


def einspielen(blob):
    """Ersetzt die Datenbank durch die Sicherung. Die bisherige Datenbank wird vorher
    als vor_wiederherstellung_<zeit>.db gesichert; die LfL-Bullenliste bleibt erhalten."""
    info = pruefen(blob)
    roh = _roh(blob)
    stempel = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    alt = os.path.join(ordner(), f"vor_wiederherstellung_{stempel}.db")
    _kopie(alt)
    neu = db.DATABASE_PATH + ".neu"
    with open(neu, "wb") as f:
        f.write(roh)
    os.replace(neu, db.DATABASE_PATH)
    db.init_db()                      # Sicherung aus älterer Version → Spalten ergänzen
    con = sqlite3.connect(db.DATABASE_PATH)
    try:
        con.execute("ATTACH DATABASE ? AS alt", (alt,))
        alt_tab = {r[0] for r in con.execute("SELECT name FROM alt.sqlite_master WHERE type='table'")}
        if "bullen" in alt_tab and not con.execute("SELECT COUNT(*) FROM bullen").fetchone()[0]:
            felder = ", ".join(db._BULLEN_FELDER)
            con.execute(f"INSERT INTO bullen ({felder}) SELECT {felder} FROM alt.bullen")
            con.execute("INSERT OR REPLACE INTO meta (key, value) SELECT key, value FROM alt.meta WHERE key LIKE 'gzl_%'")
        con.commit()
        con.execute("DETACH DATABASE alt")
    finally:
        con.close()
    info["vorher_gesichert"] = os.path.basename(alt)
    return info


def per_telegram(farm_id, token, chat_id, still=True):
    """Schickt die Sicherung des Betriebs als Datei in den Telegram-Chat."""
    import requests
    daten, name = erstellen(farm_id)
    beschriftung = (f"🗄 HerdenPilot-Sicherung vom {datetime.now().strftime('%d.%m.%Y %H:%M')}\n"
                    "Aufbewahren. Wiederherstellen: Einstellungen → Datensicherung → Sicherung einspielen.")
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendDocument",
                          data={"chat_id": chat_id, "caption": beschriftung,
                                "disable_notification": "true" if still else "false"},
                          files={"document": (name, daten, "application/gzip")}, timeout=60)
        return r.ok
    except Exception as e:
        print(f"[Sicherung] Telegram-Versand fehlgeschlagen: {e}")
        return False


def nachtlauf(app, heute=None):
    """Nächtlicher Lauf: lokale Sicherung + ggf. Versand per Telegram (täglich oder sonntags)."""
    heute = heute or datetime.now()
    with app.app_context():
        try:
            lokal_ablegen()
        except Exception as e:
            print(f"[Sicherung] Lokale Sicherung fehlgeschlagen: {e}")
        for farm in db.get_all_farms():
            fid = farm["id"]
            modus = db.get_config(fid, "sicherung_telegram", "woechentlich")
            token = db.get_config(fid, "telegram_token", "")
            chat = db.get_config(fid, "telegram_chat_id", "")
            if not (token and chat) or modus == "aus":
                continue
            if modus == "woechentlich" and heute.weekday() != 6:   # Sonntag
                continue
            per_telegram(fid, token, chat)
