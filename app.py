"""
app.py — HerdenPilot v3.3
"""

import os
import sys
import csv
from io import BytesIO, StringIO
from datetime import date, timedelta
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, flash, send_file
)

import database as db
import updater
from werkzeug.security import generate_password_hash, check_password_hash
from tierarten import TIERARTEN, I18N, KOSTEN_TYPEN, EREIGNIS_TYPEN, EREIGNIS_LABEL, KATEGORIEN, KATEGORIE_NAME
import fruchtbarkeit as fb
import gzl
import backup


def _resource_path(rel):
    # PyInstaller entpackt Templates/Static nach sys._MEIPASS
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


app = Flask(__name__,
            template_folder=_resource_path("templates"),
            static_folder=_resource_path("static"))

_EREIGNIS_KOSTEN_MAP = {
    "besamung":  "Besamung",
    "tierarzt":  "Tierarzt",
    "sonstiges": "Sonstiges",
}
_KOSTEN_EREIGNIS_MAP = {v: k for k, v in _EREIGNIS_KOSTEN_MAP.items()}
# Kosten einer Trächtigkeitsuntersuchung laufen als Tierarzt-Kosten
_TU_KOSTEN_TYP = "Tierarzt"
app.jinja_env.globals["EREIGNIS_LABEL"] = EREIGNIS_LABEL
app.config["MAX_CONTENT_LENGTH"] = 60 * 1024 * 1024   # Upload-Grenze (LfL-ZIP ca. 10 MB)
app.jinja_env.globals["KATEGORIEN"] = KATEGORIEN
app.jinja_env.globals["KATEGORIE_NAME"] = KATEGORIE_NAME


def _load_secret_key() -> str:
    key_file = os.path.join("data", "secret.key")
    os.makedirs("data", exist_ok=True)
    if os.path.exists(key_file):
        key = open(key_file).read().strip()
        if key:
            return key
    key = os.urandom(32).hex()
    with open(key_file, "w") as f:
        f.write(key)
    return key


app.secret_key = os.environ.get("SECRET_KEY") or _load_secret_key()

LOGIN_PASSWORD = os.environ.get("LOGIN_PASSWORD", "")


def _active_login_secret():
    # Rückgabe: ("env", klartext) | ("hash", hash) | (None, None)
    # Env-Variable hat Vorrang (z.B. für öffentlichen Tailscale-Funnel),
    # sonst das in den Einstellungen gesetzte, gehashte Passwort.
    if LOGIN_PASSWORD:
        return ("env", LOGIN_PASSWORD)
    fid = get_farm_id()
    if fid:
        h = db.get_config(fid, "login_password_hash", "")
        if h:
            return ("hash", h)
    return (None, None)


@app.context_processor
def inject_auth_ctx():
    mode, _ = _active_login_secret()
    return {
        "hp_auth": bool(session.get("hp_auth")),
        "login_enabled": bool(mode),
        "app_version": updater.APP_VERSION,
    }


@app.before_request
def check_login():
    if request.endpoint in ("login", "logout", "static"):
        return
    mode, _secret = _active_login_secret()
    if not mode:
        return
    if not session.get("hp_auth"):
        return redirect(url_for("login", next=request.path))


@app.route("/login", methods=["GET", "POST"])
def login():
    mode, secret = _active_login_secret()
    if not mode:
        return redirect(url_for("index"))
    error = False
    if request.method == "POST":
        pw = request.form.get("password", "")
        ok = (pw == secret) if mode == "env" else check_password_hash(secret, pw)
        if ok:
            session["hp_auth"] = True
            return redirect(request.form.get("next") or url_for("index"))
        error = True
    return render_template("login.html", error=error, next=request.args.get("next", "/"))


@app.route("/logout")
def logout():
    session.pop("hp_auth", None)
    return redirect(url_for("login"))


def get_farm_id():
    # Gemerkte IDs (Sitzung/Cookie) nur verwenden, wenn der Betrieb in der
    # aktuellen Datenbank existiert — sonst z.B. nach Tausch des data-Ordners
    # fälschlich auf die Einrichtungsseite.
    fid = session.get("farm_id")
    if fid and not db.get_farm(fid):
        session.pop("farm_id", None)
        fid = None
    if not fid:
        cand = (
            request.args.get("farm_id")
            or request.form.get("farm_id")
            or request.cookies.get("farm_id")
        )
        if cand and db.get_farm(cand):
            fid = cand
    if not fid:
        farms = db.get_all_farms()
        if len(farms) == 1:
            fid = farms[0]["id"]
    if fid:
        session["farm_id"] = fid
    return fid


@app.after_request
def persist_farm_cookie(response):
    fid = session.get("farm_id")
    if fid:
        response.set_cookie("farm_id", fid, max_age=365 * 24 * 60 * 60,
                            httponly=True, samesite="Lax")
    return response


def require_farm(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        fid = get_farm_id()
        if not fid or not db.get_farm(fid):
            return redirect(url_for("setup"))
        return f(*args, **kwargs)
    return decorated


def get_lang():
    fid = get_farm_id()
    return db.get_config(fid, "lang", "de") if fid else "de"


def t(key):
    lang = get_lang()
    return I18N.get(lang, I18N["de"]).get(key, key)


@app.route("/")
def index():
    fid = get_farm_id()
    if fid and db.get_farm(fid):
        return redirect(url_for("dashboard"))
    return redirect(url_for("setup"))


@app.route("/setup", methods=["GET", "POST"])
def setup():
    if request.method == "POST":
        farm_name = request.form.get("farm_name", "").strip()
        owner_name = request.form.get("owner_name", "").strip()
        if not farm_name:
            flash("Bitte Betriebsnamen eingeben", "error")
            return render_template("setup.html", t=t, TIERARTEN=TIERARTEN)
        fid = db.create_farm(farm_name, owner_name)
        session["farm_id"] = fid
        for name, cfg in TIERARTEN.items():
            db.upsert_tierart(fid, name, cfg["brunft"], cfg["tragzeit"], cfg["emoji"], cfg.get("tk_tage"),
                              cfg.get("trocken_tage") or 0)
        db.set_config(fid, "mig_rind_tragzeit_290", "1")
        db.set_config(fid, "lang", request.form.get("lang", "de"))
        flash("Willkommen! Farm wurde erstellt.", "success")
        return redirect(url_for("dashboard"))
    return render_template("setup.html", t=t, TIERARTEN=TIERARTEN)


@app.route("/dashboard")
@require_farm
def dashboard():
    fid = get_farm_id()
    farm = db.get_farm(fid)
    tiere = db.get_alle_tiere(fid)
    tier_count = db.get_tier_count(fid)
    gesamtkosten = db.get_gesamtkosten(fid)
    heute = date.today()

    abl, termine = fb.herde(tiere, db.get_ereignisse_je_tier(fid), heute)
    termine = fb.mit_erinnerungen(termine, db.get_erinnerungen(fid), tiere)
    gruppen = fb.gruppieren(termine, heute)

    tiere_mit_info = []
    for tier in tiere:
        info = dict(tier)
        a = abl[tier["id"]]
        info["fb"] = a
        if a["kalbung"]:
            info["erwartete_geburt"] = a["kalbung"].strftime("%d.%m.%Y")
            info["geburt_bald"] = (a["kalbung"] - heute).days <= 14
        tiere_mit_info.append(info)

    kategorie_anzahl = {k: sum(1 for t in tiere if t.get("kategorie") == k) for k, _, _, _ in KATEGORIEN}
    kalbungen_30 = sum(1 for tm in termine
                       if tm["art"] == "kalbung" and (tm["datum"] - heute).days <= 30)

    return render_template("dashboard.html",
        farm=farm, tiere=tiere_mit_info,
        tier_count=tier_count,
        gesamtkosten=gesamtkosten,
        gruppen=gruppen, kalbungen_30=kalbungen_30, kategorie_anzahl=kategorie_anzahl,
        wann=lambda tm: fb.wann(tm, heute),
        t=t)


@app.route("/tier/neu", methods=["GET", "POST"])
@require_farm
def tier_neu():
    fid = get_farm_id()
    tierarten = db.get_tierarten(fid)
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Name erforderlich", "error")
            return render_template("tier_form.html", tierarten=tierarten, t=t, tier=None)
        neu_id = db.add_tier(
            fid, name,
            request.form.get("ohrmarke", "").strip(),
            int(request.form["tierart_id"]) if request.form.get("tierart_id") else None,
            request.form.get("geburtsdatum") or None,
            request.form.get("geschlecht", "weiblich"),
            request.form.get("notiz", "").strip(),
            request.form.get("kategorie"),
        )
        db.set_vater(neu_id, fid, *gzl.aufloesen(request.form.get("vater", "")))
        flash(f"{name} wurde hinzugefügt.", "success")
        return redirect(url_for("dashboard"))
    return render_template("tier_form.html", tierarten=tierarten, t=t, tier=None)


@app.route("/tier/<int:tier_id>")
@require_farm
def tier_detail(tier_id):
    fid = get_farm_id()
    tier = db.get_tier_by_id(tier_id, fid)
    if not tier:
        flash("Tier nicht gefunden.", "error")
        return redirect(url_for("dashboard"))
    ereignisse = db.get_ereignisse_fuer_tier(tier_id, fid)
    kosten = db.get_kosten_fuer_tier(tier_id, fid)
    kosten_gesamt = sum(k["betrag"] for k in kosten)

    besamungen_count = sum(1 for e in ereignisse if e["typ"] == "besamung")
    geburten_count   = sum(1 for e in ereignisse if e["typ"] == "geburt")
    besamungskosten  = sum(k["betrag"] for k in kosten if k["typ"] == "Besamung")

    heute = date.today()
    fb_ablauf = fb.ablauf(tier, ereignisse, heute)
    erinnerungen = db.get_erinnerungen(fid, tier_id)
    fb_termine = fb.mit_erinnerungen(fb_ablauf["termine"], erinnerungen, [tier])
    vater_bulle = db.get_bulle(tier.get("vater_nr"))

    return render_template("tier_detail.html",
        tier=tier, ereignisse=ereignisse, kosten=kosten,
        kosten_gesamt=kosten_gesamt,
        besamungen_count=besamungen_count,
        geburten_count=geburten_count,
        besamungskosten=besamungskosten,
        fb_ablauf=fb_ablauf, fb_termine=fb_termine,
        erinnerungen=erinnerungen, vater_bulle=vater_bulle, heute_iso=heute.isoformat(),
        wann=lambda tm: fb.wann(tm, heute),
        t=t, KOSTEN_TYPEN=KOSTEN_TYPEN, EREIGNIS_TYPEN=EREIGNIS_TYPEN)


@app.route("/tier/<int:tier_id>/bearbeiten", methods=["GET", "POST"])
@require_farm
def tier_bearbeiten(tier_id):
    fid = get_farm_id()
    tier = db.get_tier_by_id(tier_id, fid)
    if not tier:
        return redirect(url_for("dashboard"))
    tierarten = db.get_tierarten(fid)
    if request.method == "POST":
        db.edit_tier(
            tier_id, fid,
            request.form.get("name", "").strip(),
            request.form.get("ohrmarke", "").strip(),
            int(request.form["tierart_id"]) if request.form.get("tierart_id") else None,
            request.form.get("geburtsdatum") or None,
            request.form.get("status", "Aktiv"),
            request.form.get("geschlecht", "weiblich"),
            request.form.get("notiz", "").strip(),
            request.form.get("kategorie"),
        )
        db.set_vater(tier_id, fid, *gzl.aufloesen(request.form.get("vater", "")))
        flash("Änderungen gespeichert.", "success")
        return redirect(url_for("tier_detail", tier_id=tier_id))
    return render_template("tier_form.html", tierarten=tierarten, t=t, tier=tier)


@app.route("/tier/<int:tier_id>/archivieren", methods=["POST"])
@require_farm
def tier_archivieren(tier_id):
    fid = get_farm_id()
    tier = db.get_tier_by_id(tier_id, fid)
    if tier:
        db.archiviere_tier(tier_id, fid)
        flash(f"{tier['name']} wurde archiviert.", "info")
    return redirect(url_for("dashboard"))


@app.route("/tier/<int:tier_id>/ereignis/neu", methods=["GET", "POST"])
@require_farm
def ereignis_neu(tier_id):
    fid = get_farm_id()
    tier = db.get_tier_by_id(tier_id, fid)
    if not tier:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        typ = request.form.get("typ", "sonstiges")
        ereignis_datum = request.form.get("datum", date.today().isoformat())
        stier_nr, stier_name = (gzl.aufloesen(request.form.get("stier", ""))
                                if typ == "besamung" else (None, None))
        zur_kuh = db.add_ereignis(
            fid, tier_id, typ, ereignis_datum,
            request.form.get("notiz", "").strip(),
            stier_nr, stier_name,
        )
        if zur_kuh:
            flash(f"🐄 {tier['name']} hat zum ersten Mal gekalbt und steht jetzt bei den Kühen.", "info")
        kosten_typ = _EREIGNIS_KOSTEN_MAP.get(typ) or (
            _TU_KOSTEN_TYP if typ in (fb.TK_POS, fb.TK_NEG) else None)
        if kosten_typ:
            betrag_str = request.form.get("betrag", "").strip()
            if betrag_str:
                try:
                    betrag = float(betrag_str.replace(",", "."))
                    if betrag > 0:
                        db.add_kosten(fid, tier_id, kosten_typ, betrag, ereignis_datum)
                except ValueError:
                    pass
        flash("Ereignis eingetragen.", "success")
        return redirect(url_for("tier_detail", tier_id=tier_id))
    return render_template("ereignis_form.html",
        tier=tier, t=t, bullen_da=db.bullen_info()["gesamt"] > 0,
        EREIGNIS_TYPEN=EREIGNIS_TYPEN,
        heute=date.today().isoformat())


@app.route("/tier/<int:tier_id>/ereignis/<int:ereignis_id>/loeschen", methods=["POST"])
@require_farm
def ereignis_loeschen(tier_id, ereignis_id):
    fid = get_farm_id()
    db.delete_ereignis(ereignis_id, fid)
    flash("Ereignis gelöscht.", "info")
    return redirect(url_for("tier_detail", tier_id=tier_id))


@app.route("/tier/<int:tier_id>/kosten/neu", methods=["GET", "POST"])
@require_farm
def kosten_neu(tier_id):
    fid = get_farm_id()
    tier = db.get_tier_by_id(tier_id, fid)
    if not tier:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        try:
            betrag = float(request.form.get("betrag", "0").replace(",", "."))
        except ValueError:
            betrag = 0.0
        kosten_typ   = request.form.get("typ", "Sonstiges")
        kosten_datum = request.form.get("datum", date.today().isoformat())
        kosten_notiz = request.form.get("notiz", "").strip()
        db.add_kosten(fid, tier_id, kosten_typ, betrag, kosten_datum, kosten_notiz)
        ereignis_typ = _KOSTEN_EREIGNIS_MAP.get(kosten_typ)
        if ereignis_typ:
            db.add_ereignis(fid, tier_id, ereignis_typ, kosten_datum, kosten_notiz)
        flash(f"{betrag:.2f} € eingetragen.", "success")
        return redirect(url_for("tier_detail", tier_id=tier_id))
    return render_template("kosten_form.html",
        tier=tier, t=t,
        KOSTEN_TYPEN=KOSTEN_TYPEN,
        KOSTEN_EREIGNIS_MAP=_KOSTEN_EREIGNIS_MAP,
        heute=date.today().isoformat())


@app.route("/tier/<int:tier_id>/kosten/<int:kosten_id>/loeschen", methods=["POST"])
@require_farm
def kosten_loeschen(tier_id, kosten_id):
    fid = get_farm_id()
    db.delete_kosten(kosten_id, fid)
    flash("Kosteneintrag gelöscht.", "info")
    return redirect(url_for("tier_detail", tier_id=tier_id))


@app.route("/statistik")
@require_farm
def statistik():
    fid = get_farm_id()
    return render_template("statistik.html",
        kosten_pro_tier=db.get_kosten_pro_tier(fid),
        kosten_pro_typ=db.get_kosten_pro_typ(fid),
        kosten_pro_tierart=db.get_kosten_pro_tierart(fid),
        kosten_pro_monat=db.get_kosten_pro_monat(fid, monate=12),
        besamungs_stats=db.get_besamungs_statistik(fid),
        kosten_pro_geburt=db.get_kosten_pro_geburt(fid),
        gesamtkosten=db.get_gesamtkosten(fid),
        t=t)


@app.route("/export/csv")
@require_farm
def export_csv():
    fid = get_farm_id()
    farm = db.get_farm(fid)
    tiere = db.get_alle_tiere(fid, nur_aktiv=False)
    out = StringIO()
    w = csv.writer(out, delimiter=";")
    w.writerow(["=== TIERE ==="])
    w.writerow(["Name", "Ohrmarke", "Tierart", "Kategorie", "Geburtsdatum", "Geschlecht", "Status", "Notiz"])
    for tier in tiere:
        w.writerow([tier["name"], tier["ohrmarke"] or "",
                    tier["tierart_name"] or "", KATEGORIE_NAME.get(tier.get("kategorie"), ""), tier["geburtsdatum"] or "",
                    tier.get("geschlecht") or "", tier["status"], tier.get("notiz") or ""])
    w.writerow([])
    w.writerow(["=== EREIGNISSE ==="])
    w.writerow(["Tier", "Typ", "Datum", "Notiz"])
    for tier in tiere:
        for e in db.get_ereignisse_fuer_tier(tier["id"], fid):
            w.writerow([tier["name"], EREIGNIS_LABEL.get(e["typ"], e["typ"]).split(" ", 1)[-1], e["datum"], e["notiz"] or ""])
    w.writerow([])
    w.writerow(["=== KOSTEN ==="])
    w.writerow(["Tier", "Typ", "Betrag (EUR)", "Datum", "Notiz"])
    gesamt = 0.0
    for tier in tiere:
        for k in db.get_kosten_fuer_tier(tier["id"], fid):
            w.writerow([tier["name"], k["typ"], f"{k['betrag']:.2f}", k["datum"], k["notiz"] or ""])
            gesamt += k["betrag"]
    w.writerow(["", "GESAMT", f"{gesamt:.2f}", "", ""])
    bio = BytesIO()
    bio.write(b"\xef\xbb\xbf")
    bio.write(out.getvalue().encode("utf-8"))
    bio.seek(0)
    filename = f"herdenpilot_{farm['name']}_{date.today().isoformat()}.csv"
    return send_file(bio, mimetype="text/csv", as_attachment=True, download_name=filename)


@app.route("/export/pdf")
@require_farm
def export_pdf():
    fid = get_farm_id()
    farm = db.get_farm(fid)
    tiere = db.get_alle_tiere(fid, nur_aktiv=False)
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
    bio = BytesIO()
    doc = SimpleDocTemplate(bio, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    GREEN = colors.HexColor("#2e7d32")
    BLUE  = colors.HexColor("#1565c0")
    LGREY = colors.HexColor("#f5f5f5")
    h1 = ParagraphStyle("h1", parent=styles["Title"], fontSize=18, spaceAfter=4)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=12, spaceBefore=10, spaceAfter=4, textColor=GREEN)
    h3 = ParagraphStyle("h3", parent=styles["Heading3"], fontSize=10, spaceBefore=6, spaceAfter=2)
    normal = styles["Normal"]
    def make_table(data, col_widths, header_color):
        tbl = Table(data, colWidths=col_widths)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (-1,0), header_color), ("TEXTCOLOR", (0,0), (-1,0), colors.white),
            ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"), ("FONTSIZE", (0,0), (-1,-1), 8),
            ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, LGREY]),
            ("GRID", (0,0), (-1,-1), 0.4, colors.lightgrey),
            ("LEFTPADDING", (0,0), (-1,-1), 4), ("RIGHTPADDING", (0,0), (-1,-1), 4),
            ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ]))
        return tbl
    story = []
    story.append(Paragraph(f"HerdenPilot — {farm['name']}", h1))
    story.append(Paragraph(f"Bericht vom {date.today().strftime('%d.%m.%Y')}", normal))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.grey))
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph("Tiere", h2))
    data = [["Name", "Ohrmarke", "Tierart", "Kategorie", "Geburtsdatum", "Status"]]
    for tier in tiere:
        emoji = tier.get("emoji") or ""
        data.append([tier["name"], tier["ohrmarke"] or "–", f"{emoji} {tier['tierart_name'] or '–'}", KATEGORIE_NAME.get(tier.get("kategorie"), "–"), tier["geburtsdatum"] or "–", tier["status"]])
    story.append(make_table(data, [3.6*cm, 3.2*cm, 3*cm, 2.2*cm, 2.6*cm, 2.4*cm], GREEN))
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph("Kosten-Übersicht", h2))
    kpt = db.get_kosten_pro_tier(fid)
    gesamt = db.get_gesamtkosten(fid)
    kdata = [["Tier", "Gesamt (EUR)"]]
    for k in kpt:
        kdata.append([k["name"], f"{k['gesamt']:.2f}"])
    if kpt:
        kdata.append(["GESAMT", f"{gesamt:.2f}"])
        tbl = make_table(kdata, [12*cm, 5*cm], BLUE)
        tbl.setStyle(TableStyle([("FONTNAME", (0,-1), (-1,-1), "Helvetica-Bold"), ("BACKGROUND", (0,-1), (-1,-1), colors.HexColor("#e3f2fd"))]))
        story.append(tbl)
    else:
        story.append(Paragraph("Noch keine Kosten eingetragen.", normal))
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph("Ereignisse", h2))
    for tier in tiere:
        ereignisse = db.get_ereignisse_fuer_tier(tier["id"], fid)
        if ereignisse:
            story.append(Paragraph(f"{tier.get('emoji','')}{tier['name']}", h3))
            edata = [["Typ", "Datum", "Notiz"]]
            for e in ereignisse:
                edata.append([EREIGNIS_LABEL.get(e["typ"], e["typ"]).split(" ", 1)[-1], e["datum"], e["notiz"] or ""])
            story.append(make_table(edata, [3.5*cm, 3*cm, 10.5*cm], colors.HexColor("#4a148c")))
            story.append(Spacer(1, 0.2*cm))
    doc.build(story)
    bio.seek(0)
    filename = f"herdenpilot_{farm['name']}_{date.today().isoformat()}.pdf"
    return send_file(bio, mimetype="application/pdf", as_attachment=True, download_name=filename)


@app.route("/spenden")
@require_farm
def spenden():
    fid = get_farm_id()
    tier_count = db.get_tier_count(fid)
    return render_template("spenden.html", tier_count=tier_count, t=t)


_ANLEITUNG_CACHE = {"mtime": None, "html": ""}


def _gh_slug(value, separator="-"):
    # Anker wie bei GitHub, damit die Links im Inhaltsverzeichnis überall passen
    import re
    v = value.strip().lower()
    v = re.sub(r"[^\w\- ]", "", v)
    return v.replace(" ", separator)


def _anleitung_html():
    import markdown
    from markdown.extensions.tables import TableExtension
    from markdown.extensions.toc import TocExtension
    from markdown.extensions.sane_lists import SaneListExtension
    pfad = _resource_path("ANLEITUNG.md")
    mtime = os.path.getmtime(pfad)
    if _ANLEITUNG_CACHE["mtime"] != mtime:
        with open(pfad, encoding="utf-8") as f:
            text = f.read()
        html = markdown.markdown(text, extensions=[TableExtension(), SaneListExtension(), TocExtension(slugify=_gh_slug)])
        html = (html.replace("<table>", '<div class="table-responsive"><table class="table table-sm table-bordered align-middle">')
                    .replace("</table>", "</table></div>")
                    .replace("<blockquote>", '<blockquote class="alert alert-warning py-2 px-3">'))
        _ANLEITUNG_CACHE.update(mtime=mtime, html=html)
    return _ANLEITUNG_CACHE["html"]


@app.route("/tier/<int:tier_id>/erinnerung/neu", methods=["POST"])
@require_farm
def erinnerung_neu(tier_id):
    fid = get_farm_id()
    tier = db.get_tier_by_id(tier_id, fid)
    if not tier:
        return redirect(url_for("dashboard"))
    text = request.form.get("text", "").strip()
    datum = request.form.get("datum", "").strip()
    tage = request.form.get("tage", "").strip()
    try:
        if tage:
            datum = (date.today() + timedelta(days=int(tage))).isoformat()
        datum = date.fromisoformat(datum).isoformat()
    except ValueError:
        datum = ""
    if not text or not datum:
        flash("Bitte Text und Datum (oder Anzahl Tage) angeben.", "error")
    else:
        db.add_erinnerung(fid, tier_id, datum, text)
        flash(f"🔔 Erinnerung für {date.fromisoformat(datum).strftime('%d.%m.%Y')} angelegt.", "success")
    return redirect(url_for("tier_detail", tier_id=tier_id) + "#erinnerungen")


@app.route("/tier/<int:tier_id>/erinnerung/<int:eid>/erledigt", methods=["POST"])
@require_farm
def erinnerung_erledigt(tier_id, eid):
    db.erledige_erinnerung(eid, get_farm_id())
    flash("✅ Erinnerung erledigt.", "success")
    return redirect(request.form.get("zurueck") or url_for("tier_detail", tier_id=tier_id) + "#erinnerungen")


@app.route("/tier/<int:tier_id>/erinnerung/<int:eid>/loeschen", methods=["POST"])
@require_farm
def erinnerung_loeschen(tier_id, eid):
    db.delete_erinnerung(eid, get_farm_id())
    flash("Erinnerung gelöscht.", "info")
    return redirect(url_for("tier_detail", tier_id=tier_id) + "#erinnerungen")


@app.route("/bullen", methods=["GET", "POST"])
@require_farm
def bullen():
    if request.method == "POST":
        dateien = [f for f in request.files.getlist("datei") if f and f.filename]
        if not dateien:
            flash("Bitte die ZIP-Datei der LfL auswählen.", "error")
            return redirect(url_for("bullen"))
        try:
            gesamt = {}
            for f in dateien:
                erg = gzl.importieren(f.filename, f.read())
                gesamt.update(erg["je_rasse"])
            flash(f"✅ {sum(gesamt.values()):,} Bullen eingelesen (Stand {erg['stand']}): ".replace(",", ".")
                  + ", ".join(f"{r} {n:,}".replace(",", ".") for r, n in gesamt.items()), "success")
        except Exception as e:
            flash(f"❌ Import fehlgeschlagen: {e}", "error")
        return redirect(url_for("bullen"))
    return render_template("bullen.html", info=db.bullen_info(), t=t)


@app.route("/api/bullen")
@require_farm
def bullen_api():
    return {"bullen": [
        {"nummer": b["nummer"], "name": b["name"], "rasse": b["rasse"], "gzw": b["gzw"],
         "label": f"{b['name']} — {b['rasse']} — {b['nummer']}"}
        for b in db.bullen_suchen(request.args.get("q", ""))]}


@app.route("/api/bullen/schnell")
@require_farm
def bullen_schnellwahl():
    """Auswahl ohne Tippen: zuletzt verwendete Bullen und eigene Stiere."""
    fid = get_farm_id()
    try:
        ohne = int(request.args.get("ohne", "0") or 0)
    except ValueError:
        ohne = 0
    zuletzt = []
    for b in db.bullen_zuletzt(fid):
        name = b["name"] or b["nummer"]
        if b["nummer"] and b["rasse"]:
            label = f"{name} — {b['rasse']} — {b['nummer']}"
        elif b["nummer"]:
            label = f"{name} — {b['nummer']}" if b["name"] else b["nummer"]
        else:
            label = name
        zuletzt.append({"label": label, "name": name, "rasse": b["rasse"], "gzw": b["gzw"], "nummer": b["nummer"]})
    eigene = [{"label": f"{t['name']} (eigener Stier)", "name": t["name"]}
              for t in db.eigene_stiere(fid, ohne)]
    return {"zuletzt": zuletzt, "eigene": eigene}


@app.route("/bulle/<nummer>")
@require_farm
def bulle_detail(nummer):
    import json
    b = db.get_bulle(nummer)
    if not b:
        flash("Dieser Bulle steht nicht in der eingelesenen LfL-Liste.", "info")
        return redirect(request.referrer or url_for("dashboard"))
    daten = json.loads(b.get("daten") or "{}")
    return render_template("bulle.html", b=b, daten=daten, linie=gzl.vaterlinie(nummer),
                           mv=db.get_bulle(b.get("mv_nr")), hauptwerte=gzl.HAUPTWERTE,
                           stand=db.bullen_info()["stand"], t=t)


@app.route("/anleitung")
def anleitung():
    return render_template("anleitung.html", inhalt=_anleitung_html())


@app.route("/update")
@require_farm
def update_pruefen():
    mode = updater.update_mode()
    # Windows-exe: Vergleich mit veröffentlichtem Release.
    # Pi/Server: Vergleich des laufenden Code-Stands mit GitHub (main).
    info = updater.check_for_update() if mode == "exe" else None
    code = updater.check_code_update() if mode != "exe" else None
    return render_template("update.html", info=info, code=code, t=t,
                           mode=mode,
                           running=updater.update_running())


@app.route("/update/start", methods=["POST"])
@require_farm
def update_starten():
    if updater.update_mode() != "auto":
        flash("Automatisches Update ist auf diesem Gerät nicht eingerichtet.", "error")
        return redirect(url_for("update_pruefen"))
    if not updater.update_running():
        updater.request_update("web")
    flash("🔄 Update gestartet — dauert 2–5 Minuten. Danach diese Seite neu laden.", "info")
    return redirect(url_for("update_pruefen"))


@app.route("/sicherung/herunterladen")
@require_farm
def sicherung_herunterladen():
    daten, name = backup.erstellen()
    return send_file(BytesIO(daten), mimetype="application/gzip", as_attachment=True, download_name=name)


@app.route("/sicherung/telegram", methods=["POST"])
@require_farm
def sicherung_telegram():
    fid = get_farm_id()
    token, chat = db.get_config(fid, "telegram_token", ""), db.get_config(fid, "telegram_chat_id", "")
    if not (token and chat):
        flash("Telegram ist noch nicht eingerichtet (Einstellungen → Benachrichtigungen).", "error")
    elif backup.per_telegram(fid, token, chat, still=False):
        flash("✅ Sicherung per Telegram geschickt.", "success")
    else:
        flash("❌ Versand fehlgeschlagen. Telegram-Einstellungen prüfen.", "error")
    return redirect(url_for("einstellungen") + "#sicherung")


@app.route("/sicherung/einstellung", methods=["POST"])
@require_farm
def sicherung_einstellung():
    modus = request.form.get("sicherung_telegram", "woechentlich")
    if modus in ("aus", "taeglich", "woechentlich"):
        db.set_config(get_farm_id(), "sicherung_telegram", modus)
        flash("Einstellung zur Datensicherung gespeichert.", "success")
    return redirect(url_for("einstellungen") + "#sicherung")


_WARTEND = "einspielen_wartend.db.gz"


@app.route("/sicherung/pruefen", methods=["POST"])
@require_farm
def sicherung_pruefen():
    f = request.files.get("datei")
    if not f or not f.filename:
        flash("Bitte eine Sicherungsdatei auswählen.", "error")
        return redirect(url_for("einstellungen") + "#sicherung")
    blob = f.read()
    try:
        info = backup.pruefen(blob)
    except ValueError as e:
        flash(f"❌ {e}", "error")
        return redirect(url_for("einstellungen") + "#sicherung")
    with open(os.path.join(backup.ordner(), _WARTEND), "wb") as out:
        out.write(blob)
    return render_template("sicherung_pruefen.html", info=info, dateiname=f.filename, t=t)


@app.route("/sicherung/einspielen", methods=["POST"])
@require_farm
def sicherung_einspielen():
    pfad = os.path.join(backup.ordner(), _WARTEND)
    if not os.path.exists(pfad):
        flash("Keine geprüfte Sicherung vorhanden. Bitte die Datei erneut auswählen.", "error")
        return redirect(url_for("einstellungen") + "#sicherung")
    with open(pfad, "rb") as f:
        blob = f.read()
    try:
        info = backup.einspielen(blob)
    except ValueError as e:
        flash(f"❌ {e}", "error")
        return redirect(url_for("einstellungen") + "#sicherung")
    finally:
        if os.path.exists(pfad):
            os.remove(pfad)
    flash(f"✅ Sicherung eingespielt: {info['tiere']} Tiere, {info['ereignisse']} Einträge. "
          f"Der vorherige Stand liegt als {info['vorher_gesichert']} in data/sicherungen.", "success")
    return redirect(url_for("dashboard"))


@app.route("/einstellungen", methods=["GET", "POST"])
@require_farm
def einstellungen():
    fid = get_farm_id()
    farm = db.get_farm(fid)
    if request.method == "POST":
        db.set_config(fid, "lang", request.form.get("lang", "de"))
        db.set_config(fid, "telegram_token", request.form.get("telegram_token", "").strip())
        db.set_config(fid, "telegram_chat_id", request.form.get("telegram_chat_id", "").strip())
        db.set_config(fid, "notify_telegram", "1" if "notify_telegram" in request.form else "0")
        db.set_config(fid, "notify_ntfy", "1" if "notify_ntfy" in request.form else "0")
        db.set_config(fid, "ntfy_topic", request.form.get("ntfy_topic", "").strip())
        db.set_config(fid, "ntfy_server", request.form.get("ntfy_server", "ntfy.sh").strip() or "ntfy.sh")
        db.set_config(fid, "notify_email", "1" if "notify_email" in request.form else "0")
        db.set_config(fid, "email_smtp", request.form.get("email_smtp", "").strip())
        db.set_config(fid, "email_port", request.form.get("email_port", "587").strip() or "587")
        db.set_config(fid, "email_user", request.form.get("email_user", "").strip())
        db.set_config(fid, "email_password", request.form.get("email_password", "").strip())
        db.set_config(fid, "email_to", request.form.get("email_to", "").strip())
        db.set_config(fid, "notify_time", request.form.get("notify_time", "06:00").strip() or "06:00")
        for ta in db.get_tierarten(fid):
            try:
                werte = [int(request.form.get(f"ta_{ta['id']}_{k}", "")) for k in ("brunft", "tragzeit", "tk")]
            except ValueError:
                continue
            if all(1 <= w <= 400 for w in werte):
                trocken = request.form.get(f"ta_{ta['id']}_trocken", "").strip()
                trocken = int(trocken) if trocken.isdigit() and int(trocken) <= 200 else 0   # leer = aus
                db.update_tierart_fristen(fid, ta["id"], *werte, trocken)
        if not LOGIN_PASSWORD:
            if request.form.get("login_password_remove"):
                db.set_config(fid, "login_password_hash", "")
            else:
                _new_pw = request.form.get("login_password", "").strip()
                if _new_pw:
                    db.set_config(fid, "login_password_hash", generate_password_hash(_new_pw))
                    session["hp_auth"] = True
        flash("Einstellungen gespeichert.", "success")
        return redirect(url_for("einstellungen"))
    return render_template("einstellungen.html",
        farm=farm,
        lang=db.get_config(fid, "lang", "de"),
        telegram_token=db.get_config(fid, "telegram_token", ""),
        telegram_chat_id=db.get_config(fid, "telegram_chat_id", ""),
        notify_telegram=db.get_config(fid, "notify_telegram", "1") == "1",
        notify_ntfy=db.get_config(fid, "notify_ntfy", "0") == "1",
        ntfy_topic=db.get_config(fid, "ntfy_topic", ""),
        ntfy_server=db.get_config(fid, "ntfy_server", "ntfy.sh"),
        notify_email=db.get_config(fid, "notify_email", "0") == "1",
        email_smtp=db.get_config(fid, "email_smtp", ""),
        email_port=db.get_config(fid, "email_port", "587"),
        email_user=db.get_config(fid, "email_user", ""),
        email_password=db.get_config(fid, "email_password", ""),
        email_to=db.get_config(fid, "email_to", ""),
        notify_time=db.get_config(fid, "notify_time", "06:00"),
        tierarten=db.get_tierarten(fid),
        login_env_forced=bool(LOGIN_PASSWORD),
        login_pw_set=bool(db.get_config(fid, "login_password_hash", "")),
        sicherung_letzte=backup.letzte_lokale(),
        sicherung_telegram=db.get_config(fid, "sicherung_telegram", "woechentlich"),
        t=t)


@app.route("/telegram/test", methods=["POST"])
@require_farm
def telegram_test():
    fid = get_farm_id()
    token   = db.get_config(fid, "telegram_token", "")
    chat_id = db.get_config(fid, "telegram_chat_id", "")
    if not token or not chat_id:
        flash("Bitte Token und Chat-ID eingeben und speichern.", "error")
        return redirect(url_for("einstellungen"))
    from telegram_bot import send_message
    ok = send_message(token, chat_id, "✅ HerdenPilot — Verbindung erfolgreich! 🐄")
    flash("✅ Testnachricht gesendet!" if ok else "❌ Fehler — Token oder Chat-ID prüfen.",
          "success" if ok else "error")
    return redirect(url_for("einstellungen"))


@app.route("/ntfy/test", methods=["POST"])
@require_farm
def ntfy_test():
    fid = get_farm_id()
    topic  = db.get_config(fid, "ntfy_topic", "")
    server = db.get_config(fid, "ntfy_server", "ntfy.sh")
    if not topic:
        flash("Bitte Topic eingeben und speichern.", "error")
        return redirect(url_for("einstellungen"))
    from telegram_bot import send_ntfy
    ok = send_ntfy(topic, "✅ HerdenPilot — ntfy.sh Verbindung erfolgreich! 🐄", server)
    flash("✅ Testmeldung gesendet!" if ok else "❌ Fehler — Topic oder Server prüfen.",
          "success" if ok else "error")
    return redirect(url_for("einstellungen"))


@app.route("/email/test", methods=["POST"])
@require_farm
def email_test():
    fid = get_farm_id()
    smtp = db.get_config(fid, "email_smtp", "")
    port = db.get_config(fid, "email_port", "587")
    user = db.get_config(fid, "email_user", "")
    pw   = db.get_config(fid, "email_password", "")
    to   = db.get_config(fid, "email_to", "")
    if not smtp or not user or not pw or not to:
        flash("Bitte alle E-Mail-Felder ausfüllen und speichern.", "error")
        return redirect(url_for("einstellungen"))
    from telegram_bot import send_email_notification
    ok = send_email_notification(smtp, port, user, pw, to,
                                  "✅ HerdenPilot — Verbindung erfolgreich",
                                  "✅ HerdenPilot — E-Mail Verbindung erfolgreich! 🐄")
    flash("✅ Test-E-Mail gesendet!" if ok else "❌ Fehler — SMTP-Einstellungen prüfen.",
          "success" if ok else "error")
    return redirect(url_for("einstellungen"))


@app.errorhandler(404)
def not_found(e):
    return render_template("404.html", t=t), 404


@app.errorhandler(500)
def server_error(e):
    return render_template("500.html", t=t), 500


if __name__ == "__main__":
    db.init_db()
    from telegram_bot import start_scheduler
    start_scheduler(app)
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
