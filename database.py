"""
database.py — SQLite für HerdenPilot v3.3
"""

import sqlite3
import os
from datetime import date, timedelta
import uuid

DATABASE_PATH = os.environ.get("DATABASE_PATH", "./data/tierkalb.db")


def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    os.makedirs(os.path.dirname(DATABASE_PATH) or ".", exist_ok=True)
    conn = get_connection()
    c = conn.cursor()
    c.executescript("""
        CREATE TABLE IF NOT EXISTS farms (
            id          TEXT PRIMARY KEY,
            name        TEXT NOT NULL,
            owner_name  TEXT,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
            timezone    TEXT DEFAULT 'Europe/Berlin'
        );
        CREATE TABLE IF NOT EXISTS config (
            farm_id TEXT NOT NULL,
            key     TEXT NOT NULL,
            value   TEXT,
            PRIMARY KEY (farm_id, key),
            FOREIGN KEY (farm_id) REFERENCES farms(id)
        );
        CREATE TABLE IF NOT EXISTS tierarten (
            id             INTEGER PRIMARY KEY AUTOINCREMENT,
            farm_id        TEXT NOT NULL,
            name           TEXT NOT NULL,
            brunft_zyklus  INTEGER,
            tragzeit       INTEGER,
            emoji          TEXT,
            FOREIGN KEY (farm_id) REFERENCES farms(id),
            UNIQUE(farm_id, name)
        );
        CREATE TABLE IF NOT EXISTS tiere (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            farm_id      TEXT NOT NULL,
            name         TEXT NOT NULL,
            ohrmarke     TEXT,
            tierart_id   INTEGER,
            geburtsdatum DATE,
            geschlecht   TEXT DEFAULT 'weiblich',
            status       TEXT DEFAULT 'Aktiv',
            notiz        TEXT,
            created_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (farm_id) REFERENCES farms(id),
            FOREIGN KEY (tierart_id) REFERENCES tierarten(id)
        );
        CREATE TABLE IF NOT EXISTS ereignisse (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            tier_id    INTEGER NOT NULL,
            farm_id    TEXT NOT NULL,
            typ        TEXT NOT NULL,
            datum      DATE NOT NULL,
            notiz      TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (tier_id) REFERENCES tiere(id),
            FOREIGN KEY (farm_id) REFERENCES farms(id)
        );
        CREATE TABLE IF NOT EXISTS kosten (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            tier_id    INTEGER NOT NULL,
            farm_id    TEXT NOT NULL,
            typ        TEXT NOT NULL,
            betrag     REAL NOT NULL,
            datum      DATE NOT NULL,
            notiz      TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (tier_id) REFERENCES tiere(id),
            FOREIGN KEY (farm_id) REFERENCES farms(id)
        );
        CREATE TABLE IF NOT EXISTS erinnerungen (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            farm_id     TEXT NOT NULL,
            tier_id     INTEGER NOT NULL,
            datum       DATE NOT NULL,
            text        TEXT NOT NULL,
            erledigt    INTEGER NOT NULL DEFAULT 0,
            erledigt_am DATE,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (tier_id) REFERENCES tiere(id),
            FOREIGN KEY (farm_id) REFERENCES farms(id)
        );
        -- LfL-Bullenliste (GZL): Nachschlagedaten, für alle Betriebe gleich
        CREATE TABLE IF NOT EXISTS bullen (
            nummer     TEXT PRIMARY KEY,
            name       TEXT NOT NULL,
            rasse      TEXT,
            rasse_code TEXT,
            vater_nr   TEXT,
            vater_name TEXT,
            mv_nr      TEXT,
            mv_name    TEXT,
            gzw        INTEGER,
            mw         INTEGER,
            fw         INTEGER,
            fit        INTEGER,
            daten      TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_bullen_name ON bullen(name);
        CREATE TABLE IF NOT EXISTS meta (
            key   TEXT PRIMARY KEY,
            value TEXT
        );
    """)
    # Aufräumen: Beim Bearbeiten wurde früher bei leeren Feldern der Text "None" gespeichert
    for col in ("ohrmarke", "notiz", "geburtsdatum"):
        conn.execute(f"UPDATE tiere SET {col} = NULL WHERE {col} = 'None'")
    # Stier bei der Besamung, Vater am Tier
    for tabelle, col in [("ereignisse", "stier_nr"), ("ereignisse", "stier_name"),
                         ("tiere", "vater_nr"), ("tiere", "vater_name")]:
        try:
            conn.execute(f"ALTER TABLE {tabelle} ADD COLUMN {col} TEXT")
        except Exception:
            pass
    for col, definition in [("geschlecht", "TEXT DEFAULT 'weiblich'"), ("notiz", "TEXT")]:
        try:
            conn.execute(f"ALTER TABLE tiere ADD COLUMN {col} {definition}")
        except Exception:
            pass
    # Kategorie je Tier (Kuh / Färse / Kalb / Stier). Bestehende Tiere: weiblich = Kuh, männlich = Stier.
    try:
        conn.execute("ALTER TABLE tiere ADD COLUMN kategorie TEXT")
    except Exception:
        pass
    conn.execute("""UPDATE tiere SET kategorie = CASE WHEN geschlecht = 'männlich' THEN 'stier' ELSE 'kuh' END
                    WHERE kategorie IS NULL""")
    # Tag der Trächtigkeitsuntersuchung je Tierart (Rind: Tag 28)
    try:
        conn.execute("ALTER TABLE tierarten ADD COLUMN tk_tag INTEGER")
    except Exception:
        pass
    # Trockenstellen: Tage vor der Kalbung (Rind 60). 0 = bewusst ausgeschaltet.
    try:
        conn.execute("ALTER TABLE tierarten ADD COLUMN trocken_tage INTEGER")
    except Exception:
        pass
    from tierarten import TIERARTEN
    for name, cfg in TIERARTEN.items():
        conn.execute("UPDATE tierarten SET tk_tag = ? WHERE name = ? AND tk_tag IS NULL",
                     (cfg.get("tk_tage"), name))
        conn.execute("UPDATE tierarten SET trocken_tage = ? WHERE name = ? AND trocken_tage IS NULL",
                     (cfg.get("trocken_tage") or 0, name))
    # Einmalig: Rinder-Tragzeit 280 → 290 Tage (Fleckvieh). Danach in den Einstellungen änderbar.
    for (fid,) in conn.execute("SELECT id FROM farms").fetchall():
        done = conn.execute("SELECT 1 FROM config WHERE farm_id = ? AND key = 'mig_rind_tragzeit_290'",
                            (fid,)).fetchone()
        if not done:
            conn.execute("UPDATE tierarten SET tragzeit = 290 WHERE farm_id = ? AND name = 'Rinder' AND tragzeit = 280",
                         (fid,))
            conn.execute("INSERT OR REPLACE INTO config (farm_id, key, value) VALUES (?, 'mig_rind_tragzeit_290', '1')",
                         (fid,))
    conn.commit()
    conn.close()


def create_farm(farm_name, owner_name=None):
    farm_id = str(uuid.uuid4())[:12]
    conn = get_connection()
    conn.execute("INSERT INTO farms (id, name, owner_name) VALUES (?, ?, ?)",
                 (farm_id, farm_name, owner_name))
    conn.commit()
    conn.close()
    return farm_id


def get_farm(farm_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM farms WHERE id = ?", (farm_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_farms():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM farms").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def set_config(farm_id, key, value):
    conn = get_connection()
    conn.execute("INSERT OR REPLACE INTO config (farm_id, key, value) VALUES (?, ?, ?)",
                 (farm_id, key, value))
    conn.commit()
    conn.close()


def get_config(farm_id, key, default=None):
    conn = get_connection()
    row = conn.execute("SELECT value FROM config WHERE farm_id = ? AND key = ?",
                       (farm_id, key)).fetchone()
    conn.close()
    return row["value"] if row else default


def upsert_tierart(farm_id, name, brunft, tragzeit, emoji, tk_tag=None, trocken_tage=None):
    conn = get_connection()
    conn.execute("""
        INSERT INTO tierarten (farm_id, name, brunft_zyklus, tragzeit, emoji, tk_tag, trocken_tage)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(farm_id, name) DO UPDATE SET
            brunft_zyklus = excluded.brunft_zyklus,
            tragzeit = excluded.tragzeit,
            emoji = excluded.emoji,
            tk_tag = COALESCE(excluded.tk_tag, tierarten.tk_tag),
            trocken_tage = COALESCE(excluded.trocken_tage, tierarten.trocken_tage)
    """, (farm_id, name, brunft, tragzeit, emoji, tk_tag, trocken_tage))
    conn.commit()
    conn.close()


def update_tierart_fristen(farm_id, tierart_id, brunft_zyklus, tragzeit, tk_tag, trocken_tage=0):
    conn = get_connection()
    conn.execute("""
        UPDATE tierarten SET brunft_zyklus = ?, tragzeit = ?, tk_tag = ?, trocken_tage = ?
        WHERE id = ? AND farm_id = ?
    """, (brunft_zyklus, tragzeit, tk_tag, trocken_tage or 0, tierart_id, farm_id))
    conn.commit()
    conn.close()


def get_ereignisse_je_tier(farm_id):
    """Alle Ereignisse eines Betriebs, gruppiert nach Tier (für die Terminliste)."""
    conn = get_connection()
    rows = conn.execute("SELECT tier_id, typ, datum FROM ereignisse WHERE farm_id = ?",
                        (farm_id,)).fetchall()
    conn.close()
    result = {}
    for r in rows:
        result.setdefault(r["tier_id"], []).append({"typ": r["typ"], "datum": r["datum"]})
    return result


def get_tierarten(farm_id):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM tierarten WHERE farm_id = ? ORDER BY name",
                        (farm_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_tier(farm_id, name, ohrmarke, tierart_id, geburtsdatum=None,
             geschlecht="weiblich", notiz="", kategorie=None):
    from tierarten import kategorie_pruefen
    conn = get_connection()
    cur = conn.execute(
        """INSERT INTO tiere (farm_id, name, ohrmarke, tierart_id,
           geburtsdatum, geschlecht, notiz, kategorie) VALUES (?,?,?,?,?,?,?,?)""",
        (farm_id, name, ohrmarke or None, tierart_id,
         geburtsdatum or None, geschlecht, notiz or None,
         kategorie_pruefen(kategorie, geschlecht)))
    tier_id = cur.lastrowid
    conn.commit()
    conn.close()
    return tier_id


def edit_tier(tier_id, farm_id, name, ohrmarke, tierart_id,
              geburtsdatum, status, geschlecht, notiz, kategorie=None):
    from tierarten import kategorie_pruefen
    conn = get_connection()
    conn.execute("""
        UPDATE tiere SET name=?, ohrmarke=?, tierart_id=?,
        geburtsdatum=?, status=?, geschlecht=?, notiz=?, kategorie=?
        WHERE id=? AND farm_id=?
    """, (name, ohrmarke or None, tierart_id,
          geburtsdatum or None, status, geschlecht,
          notiz or None, kategorie_pruefen(kategorie, geschlecht), tier_id, farm_id))
    conn.commit()
    conn.close()


def archiviere_tier(tier_id, farm_id):
    conn = get_connection()
    conn.execute("UPDATE tiere SET status='Archiviert' WHERE id=? AND farm_id=?",
                 (tier_id, farm_id))
    conn.commit()
    conn.close()


def get_tier_count(farm_id):
    conn = get_connection()
    count = conn.execute("SELECT COUNT(*) FROM tiere WHERE farm_id=? AND status='Aktiv'",
                         (farm_id,)).fetchone()[0]
    conn.close()
    return count


def get_alle_tiere(farm_id, nur_aktiv=True):
    conn = get_connection()
    where = "AND t.status='Aktiv'" if nur_aktiv else ""
    rows = conn.execute(f"""
        SELECT t.*, ta.name AS tierart_name,
               ta.brunft_zyklus, ta.tragzeit, ta.tk_tag, ta.trocken_tage, ta.emoji
        FROM tiere t
        LEFT JOIN tierarten ta ON t.tierart_id = ta.id
        WHERE t.farm_id=? {where}
        ORDER BY t.name
    """, (farm_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_tier_by_id(tier_id, farm_id):
    conn = get_connection()
    row = conn.execute("""
        SELECT t.*, ta.name AS tierart_name,
               ta.brunft_zyklus, ta.tragzeit, ta.tk_tag, ta.trocken_tage, ta.emoji
        FROM tiere t
        LEFT JOIN tierarten ta ON t.tierart_id = ta.id
        WHERE t.id=? AND t.farm_id=?
    """, (tier_id, farm_id)).fetchone()
    conn.close()
    return dict(row) if row else None


def add_ereignis(farm_id, tier_id, typ, datum, notiz="", stier_nr=None, stier_name=None):
    """Trägt ein Ereignis ein. Rückgabe True, wenn dadurch eine Färse zur Kuh wurde (erste Kalbung).
    Bei Besamungen: steht nur eine Bullennummer in der Notiz, wird sie als Stier übernommen."""
    import re
    conn = get_connection()
    if typ == "besamung" and not stier_nr and notiz:
        m = re.search(r"\b(\d{12,15})\b", notiz)
        if m:
            stier_nr = m.group(1)
    if typ == "besamung" and stier_nr and not stier_name:
        b = conn.execute("SELECT name FROM bullen WHERE nummer = ?", (stier_nr,)).fetchone()
        stier_name = b["name"] if b else None
    conn.execute(
        "INSERT INTO ereignisse (farm_id, tier_id, typ, datum, notiz, stier_nr, stier_name) VALUES (?,?,?,?,?,?,?)",
        (farm_id, tier_id, typ, datum, notiz or None, stier_nr, stier_name))
    zur_kuh = False
    if typ == "geburt":
        cur = conn.execute("UPDATE tiere SET kategorie = 'kuh' WHERE id = ? AND farm_id = ? AND kategorie = 'faerse'",
                           (tier_id, farm_id))
        zur_kuh = cur.rowcount > 0
    conn.commit()
    conn.close()
    return zur_kuh


def delete_ereignis(ereignis_id, farm_id):
    conn = get_connection()
    conn.execute("DELETE FROM ereignisse WHERE id=? AND farm_id=?", (ereignis_id, farm_id))
    conn.commit()
    conn.close()


def get_ereignisse_fuer_tier(tier_id, farm_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM ereignisse WHERE tier_id=? AND farm_id=? ORDER BY datum DESC",
        (tier_id, farm_id)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_letztes_ereignis(tier_id, farm_id, typ):
    conn = get_connection()
    row = conn.execute("""
        SELECT * FROM ereignisse
        WHERE tier_id=? AND farm_id=? AND typ=?
        ORDER BY datum DESC LIMIT 1
    """, (tier_id, farm_id, typ)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_upcoming_geburten(farm_id, days=30):
    today = date.today().isoformat()
    future = (date.today() + timedelta(days=days)).isoformat()
    conn = get_connection()
    rows = conn.execute("""
        SELECT t.id, t.name, ta.tragzeit, ta.emoji,
            e.datum AS letzte_besamung,
            date(e.datum, '+' || CAST(ta.tragzeit AS TEXT) || ' days') AS erwartete_geburt
        FROM tiere t
        JOIN tierarten ta ON t.tierart_id = ta.id
        JOIN ereignisse e ON e.tier_id = t.id AND e.farm_id = t.farm_id AND e.typ = 'besamung'
        WHERE t.farm_id = ? AND t.status = 'Aktiv'
          AND e.id = (
              SELECT e2.id FROM ereignisse e2
              WHERE e2.tier_id = t.id AND e2.farm_id = t.farm_id AND e2.typ = 'besamung'
              ORDER BY e2.datum DESC LIMIT 1
          )
          AND date(e.datum, '+' || CAST(ta.tragzeit AS TEXT) || ' days') BETWEEN ? AND ?
        ORDER BY erwartete_geburt
    """, (farm_id, today, future)).fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        if d["erwartete_geburt"]:
            try:
                eb = date.fromisoformat(d["erwartete_geburt"])
                d["erwartete_geburt_fmt"] = eb.strftime("%d.%m.%Y")
                d["tage_bis_geburt"] = (eb - date.today()).days
            except Exception:
                d["erwartete_geburt_fmt"] = d["erwartete_geburt"]
                d["tage_bis_geburt"] = 0
        result.append(d)
    return result


def add_kosten(farm_id, tier_id, typ, betrag, datum, notiz=""):
    conn = get_connection()
    conn.execute(
        "INSERT INTO kosten (farm_id, tier_id, typ, betrag, datum, notiz) VALUES (?,?,?,?,?,?)",
        (farm_id, tier_id, typ, betrag, datum, notiz or None))
    conn.commit()
    conn.close()


def delete_kosten(kosten_id, farm_id):
    conn = get_connection()
    conn.execute("DELETE FROM kosten WHERE id=? AND farm_id=?", (kosten_id, farm_id))
    conn.commit()
    conn.close()


def get_kosten_fuer_tier(tier_id, farm_id):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM kosten WHERE tier_id=? AND farm_id=? ORDER BY datum DESC",
        (tier_id, farm_id)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_gesamtkosten(farm_id):
    conn = get_connection()
    val = conn.execute(
        "SELECT COALESCE(SUM(betrag), 0) FROM kosten WHERE farm_id=?",
        (farm_id,)).fetchone()[0]
    conn.close()
    return float(val)


def get_kosten_pro_tier(farm_id):
    conn = get_connection()
    rows = conn.execute("""
        SELECT t.id, t.name, COALESCE(SUM(k.betrag), 0) AS gesamt
        FROM tiere t
        LEFT JOIN kosten k ON k.tier_id = t.id AND k.farm_id = t.farm_id
        WHERE t.farm_id = ? AND t.status = 'Aktiv'
        GROUP BY t.id ORDER BY gesamt DESC
    """, (farm_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_kosten_pro_typ(farm_id):
    conn = get_connection()
    rows = conn.execute("""
        SELECT typ, COALESCE(SUM(betrag), 0) AS gesamt
        FROM kosten WHERE farm_id=?
        GROUP BY typ ORDER BY gesamt DESC
    """, (farm_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_kosten_pro_tierart(farm_id):
    conn = get_connection()
    rows = conn.execute("""
        SELECT
            COALESCE(ta.name, 'Unbekannt') AS tierart_name,
            COALESCE(ta.emoji, '🐾') AS emoji,
            COALESCE(SUM(k.betrag), 0) AS gesamt
        FROM tiere t
        LEFT JOIN tierarten ta ON t.tierart_id = ta.id
        LEFT JOIN kosten k ON k.tier_id = t.id AND k.farm_id = t.farm_id
        WHERE t.farm_id = ? AND t.status = 'Aktiv'
        GROUP BY ta.id
        HAVING gesamt > 0
        ORDER BY gesamt DESC
    """, (farm_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_kosten_pro_monat(farm_id, monate=12):
    conn = get_connection()
    rows = conn.execute("""
        SELECT strftime('%Y-%m', datum) AS monat,
               COALESCE(SUM(betrag), 0) AS gesamt
        FROM kosten
        WHERE farm_id = ?
          AND datum >= date('now', '-' || ? || ' months')
        GROUP BY strftime('%Y-%m', datum)
        ORDER BY monat
    """, (farm_id, monate)).fetchall()
    conn.close()
    db_data = {r["monat"]: round(float(r["gesamt"]), 2) for r in rows}
    result = []
    for i in range(monate - 1, -1, -1):
        m = (date.today().replace(day=1) - timedelta(days=i * 28))
        key = m.strftime("%Y-%m")
        label = m.strftime("%b %Y")
        result.append({"monat": key, "label": label, "gesamt": db_data.get(key, 0.0)})
    return result


def get_besamungs_statistik(farm_id):
    conn = get_connection()
    rows = conn.execute("""
        SELECT t.name AS tier_name, t.id AS tier_id,
            SUM(CASE WHEN e.typ='besamung' THEN 1 ELSE 0 END) AS besamungen,
            SUM(CASE WHEN e.typ='geburt'   THEN 1 ELSE 0 END) AS geburten
        FROM tiere t
        LEFT JOIN ereignisse e ON e.tier_id=t.id AND e.farm_id=t.farm_id
        WHERE t.farm_id=? AND t.status='Aktiv'
        GROUP BY t.id
        HAVING besamungen > 0 OR geburten > 0
        ORDER BY t.name
    """, (farm_id,)).fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        b = d["besamungen"] or 0
        g = d["geburten"] or 0
        d["erfolgsrate"] = round(g / b * 100) if b > 0 else 0
        result.append(d)
    return result


def get_kosten_pro_geburt(farm_id):
    conn = get_connection()
    rows = conn.execute("""
        SELECT t.id AS tier_id, t.name AS tier_name,
               COALESCE(ta.emoji, '🐄') AS emoji,
               COUNT(DISTINCT e_g.id) AS geburten,
               COALESCE(SUM(k.betrag), 0) AS besamungskosten
        FROM tiere t
        LEFT JOIN tierarten ta ON t.tierart_id = ta.id
        LEFT JOIN ereignisse e_g ON e_g.tier_id = t.id AND e_g.farm_id = t.farm_id AND e_g.typ = 'geburt'
        LEFT JOIN kosten k ON k.tier_id = t.id AND k.farm_id = t.farm_id AND k.typ = 'Besamung'
        WHERE t.farm_id = ? AND t.status = 'Aktiv'
          AND EXISTS (
              SELECT 1 FROM ereignisse e_b
              WHERE e_b.tier_id = t.id AND e_b.farm_id = t.farm_id AND e_b.typ = 'besamung'
          )
        GROUP BY t.id
        ORDER BY besamungskosten DESC
    """, (farm_id,)).fetchall()
    conn.close()
    result = []
    for r in rows:
        d = dict(r)
        conn2 = get_connection()
        d["besamungen"] = conn2.execute(
            "SELECT COUNT(*) FROM ereignisse WHERE tier_id=? AND farm_id=? AND typ='besamung'",
            (d["tier_id"], farm_id)).fetchone()[0]
        conn2.close()
        g  = d["geburten"] or 0
        bk = d["besamungskosten"] or 0
        d["kosten_pro_geburt"] = round(bk / g, 2) if g > 0 else None
        result.append(d)
    return result


def get_faellige_impfungen(farm_id, vorlauf_tage=30):
    # Nur Tiere mit mindestens einer eingetragenen Impfung erinnern —
    # "nie geimpft" würde sonst die ganze Herde listen und das Dashboard dominieren.
    grenze_tage = 365 - vorlauf_tage
    conn = get_connection()
    rows = conn.execute("""
        SELECT t.id, t.name,
               COALESCE(ta.emoji, '🐄') AS emoji,
               MAX(e.datum) AS letzte_impfung,
               CAST(julianday('now') - julianday(MAX(e.datum)) AS INTEGER) AS tage_seit_impfung
        FROM tiere t
        LEFT JOIN tierarten ta ON t.tierart_id = ta.id
        JOIN ereignisse e ON e.tier_id = t.id AND e.farm_id = t.farm_id AND e.typ = 'impfung'
        WHERE t.farm_id = ? AND t.status = 'Aktiv'
        GROUP BY t.id
        HAVING julianday('now') - julianday(MAX(e.datum)) > ?
        ORDER BY letzte_impfung ASC
    """, (farm_id, grenze_tage)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------------------
# Erinnerungen (individuelle Termine je Tier, z. B. Zysten-Kontrolle)
# ---------------------------------------------------------------------------

def add_erinnerung(farm_id, tier_id, datum, text):
    conn = get_connection()
    cur = conn.execute("INSERT INTO erinnerungen (farm_id, tier_id, datum, text) VALUES (?,?,?,?)",
                       (farm_id, tier_id, datum, text.strip()))
    conn.commit()
    conn.close()
    return cur.lastrowid


def get_erinnerungen(farm_id, tier_id=None, nur_offen=True):
    conn = get_connection()
    sql = "SELECT * FROM erinnerungen WHERE farm_id = ?"
    args = [farm_id]
    if tier_id is not None:
        sql += " AND tier_id = ?"
        args.append(tier_id)
    if nur_offen:
        sql += " AND erledigt = 0"
    rows = conn.execute(sql + " ORDER BY datum, id", args).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def erledige_erinnerung(erinnerung_id, farm_id):
    conn = get_connection()
    cur = conn.execute("UPDATE erinnerungen SET erledigt = 1, erledigt_am = date('now') "
                       "WHERE id = ? AND farm_id = ? AND erledigt = 0", (erinnerung_id, farm_id))
    conn.commit()
    conn.close()
    return cur.rowcount > 0


def delete_erinnerung(erinnerung_id, farm_id):
    conn = get_connection()
    conn.execute("DELETE FROM erinnerungen WHERE id = ? AND farm_id = ?", (erinnerung_id, farm_id))
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# LfL-Bullenliste
# ---------------------------------------------------------------------------

_BULLEN_FELDER = ("nummer", "name", "rasse", "rasse_code", "vater_nr", "vater_name",
                  "mv_nr", "mv_name", "gzw", "mw", "fw", "fit", "daten")


def bullen_speichern(bullen, stand, je_rasse):
    """Neuer Import überschreibt je Bullennummer; Bullen anderer Rassen bleiben."""
    import json
    conn = get_connection()
    conn.executemany(
        f"INSERT OR REPLACE INTO bullen ({', '.join(_BULLEN_FELDER)}) "
        f"VALUES ({', '.join('?' for _ in _BULLEN_FELDER)})",
        [tuple(b.get(f) for f in _BULLEN_FELDER) for b in bullen])
    conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('gzl_stand', ?)", (stand,))
    conn.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('gzl_import', ?)",
                 (json.dumps(je_rasse, ensure_ascii=False),))
    conn.commit()
    conn.close()


def bullen_info():
    """Stand der Liste und Anzahl je Rasse (aus der Tabelle)."""
    conn = get_connection()
    stand = conn.execute("SELECT value FROM meta WHERE key = 'gzl_stand'").fetchone()
    rows = conn.execute("SELECT rasse, COUNT(*) AS n FROM bullen GROUP BY rasse ORDER BY n DESC").fetchall()
    conn.close()
    return {"stand": stand["value"] if stand else None,
            "je_rasse": [(r["rasse"], r["n"]) for r in rows],
            "gesamt": sum(r["n"] for r in rows)}


def get_bulle(nummer):
    if not nummer:
        return None
    conn = get_connection()
    row = conn.execute("SELECT * FROM bullen WHERE nummer = ?", (str(nummer),)).fetchone()
    conn.close()
    return dict(row) if row else None


def bullen_nach_name(name):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM bullen WHERE upper(name) = upper(?)", (name.strip(),)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def bullen_suchen(q, limit=15):
    q = (q or "").strip()
    if len(q) < 2:
        return []
    conn = get_connection()
    if q.isdigit():
        rows = conn.execute("SELECT * FROM bullen WHERE nummer LIKE ? ORDER BY name LIMIT ?",
                            (f"%{q}%", limit)).fetchall()
    else:
        rows = conn.execute("""SELECT * FROM bullen WHERE upper(name) LIKE upper(?)
                               ORDER BY CASE WHEN upper(name) LIKE upper(?) THEN 0 ELSE 1 END,
                                        gzw DESC LIMIT ?""",
                            (f"%{q}%", f"{q}%", limit)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def set_stier(ereignis_id, farm_id, stier_nr, stier_name):
    conn = get_connection()
    conn.execute("UPDATE ereignisse SET stier_nr = ?, stier_name = ? WHERE id = ? AND farm_id = ?",
                 (stier_nr, stier_name, ereignis_id, farm_id))
    conn.commit()
    conn.close()


def set_vater(tier_id, farm_id, vater_nr, vater_name):
    conn = get_connection()
    conn.execute("UPDATE tiere SET vater_nr = ?, vater_name = ? WHERE id = ? AND farm_id = ?",
                 (vater_nr, vater_name, tier_id, farm_id))
    conn.commit()
    conn.close()


def besamungs_notizen_uebernehmen():
    """Bullennummer aus der Notiz einer Besamung ins Stier-Feld übernehmen (einmalig je Eintrag).
    Nur eindeutige Nummern; ein Name allein wird nicht übernommen."""
    import re
    conn = get_connection()
    rows = conn.execute("""SELECT id, notiz FROM ereignisse
                           WHERE typ = 'besamung' AND stier_nr IS NULL AND notiz IS NOT NULL""").fetchall()
    n = 0
    for r in rows:
        m = re.search(r"\b(\d{12,15})\b", r["notiz"])
        if not m:
            continue
        b = conn.execute("SELECT name FROM bullen WHERE nummer = ?", (m.group(1),)).fetchone()
        conn.execute("UPDATE ereignisse SET stier_nr = ?, stier_name = ? WHERE id = ?",
                     (m.group(1), b["name"] if b else None, r["id"]))
        n += 1
    # Nummer schon bekannt, Name fehlt noch (z. B. vor dem ersten Import eingetragen) → aus der Liste ergänzen
    conn.execute("""UPDATE ereignisse SET stier_name = (SELECT name FROM bullen WHERE nummer = ereignisse.stier_nr)
                    WHERE stier_nr IS NOT NULL AND stier_name IS NULL
                      AND EXISTS (SELECT 1 FROM bullen WHERE nummer = ereignisse.stier_nr)""")
    conn.execute("""UPDATE tiere SET vater_name = (SELECT name FROM bullen WHERE nummer = tiere.vater_nr)
                    WHERE vater_nr IS NOT NULL AND vater_name IS NULL
                      AND EXISTS (SELECT 1 FROM bullen WHERE nummer = tiere.vater_nr)""")
    conn.commit()
    conn.close()
    return n


def bullen_zuletzt(farm_id, limit=8):
    """Bullen, die auf dem Betrieb zuletzt verwendet wurden (Besamungen, dann Väter am Tier)."""
    conn = get_connection()
    rows = conn.execute("""
        SELECT stier_nr AS nummer, MAX(stier_name) AS name, MAX(datum) AS zuletzt
        FROM ereignisse
        WHERE farm_id = ? AND typ = 'besamung' AND (stier_nr IS NOT NULL OR stier_name IS NOT NULL)
        GROUP BY COALESCE(stier_nr, upper(stier_name))
        ORDER BY zuletzt DESC LIMIT ?""", (farm_id, limit)).fetchall()
    ergebnis = [dict(r) for r in rows]
    gesehen = {(r["nummer"] or (r["name"] or "").upper()) for r in ergebnis}
    for r in conn.execute("""SELECT DISTINCT vater_nr AS nummer, vater_name AS name FROM tiere
                             WHERE farm_id = ? AND (vater_nr IS NOT NULL OR vater_name IS NOT NULL)""",
                          (farm_id,)).fetchall():
        key = r["nummer"] or (r["name"] or "").upper()
        if key not in gesehen and len(ergebnis) < limit:
            gesehen.add(key)
            ergebnis.append(dict(r))
    for r in ergebnis:
        b = conn.execute("SELECT name, rasse, gzw FROM bullen WHERE nummer = ?", (r["nummer"],)).fetchone() if r["nummer"] else None
        r["rasse"], r["gzw"] = (b["rasse"], b["gzw"]) if b else (None, None)
        if b and not r["name"]:
            r["name"] = b["name"]
    conn.close()
    return ergebnis


def eigene_stiere(farm_id, ohne_tier_id=None):
    conn = get_connection()
    rows = conn.execute("""SELECT id, name, ohrmarke FROM tiere
                           WHERE farm_id = ? AND status = 'Aktiv' AND kategorie = 'stier' AND id != ?
                           ORDER BY name""", (farm_id, ohne_tier_id or -1)).fetchall()
    conn.close()
    return [dict(r) for r in rows]
