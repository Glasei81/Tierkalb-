# HerdenPilot — Roadmap & Entwicklungsprotokoll

> Lebendes Dokument. Es hält fest, **was** gebaut wurde, **warum** — und **wie man einen Schritt zurückgeht**.
> Bei jeder größeren Änderung hier nachtragen (siehe [Pflege](#9-pflege-dieses-dokuments)).

**Inhalt**
1. [Aktueller Stand](#1-aktueller-stand)
2. [Entwicklungsverlauf](#2-entwicklungsverlauf)
3. [Entscheidungen — mit Begründung und Rückweg](#3-entscheidungen)
4. [Fehler & Lehren](#4-fehler--lehren)
5. [Offene Punkte](#5-offene-punkte)
6. [Ideen-Speicher](#6-ideen-speicher)
7. [Gesprächsleitfaden Vinzenz](#7-gesprächsleitfaden-vinzenz)
8. [Einen Schritt zurück — so geht's](#8-einen-schritt-zurück--so-gehts)
9. [Pflege dieses Dokuments](#9-pflege-dieses-dokuments)

---

## 1. Aktueller Stand

*Stand: 18.11.2026*

**Was HerdenPilot kann**
- Tiere verwalten; Brunft, Besamung, Trächtigkeitskontrolle, Geburt, Impfung, Tierarzt, Kosten
- Dashboard mit Warnungen (Geburt bald, Brunft in 7 Tagen, TK fällig, Impfung fällig)
- Statistik (Kosten, Besamungserfolg, Kosten pro Geburt), Export als CSV und PDF
- Tägliche Meldung über **Telegram, ntfy.sh und/oder E-Mail** — Uhrzeit je Betrieb einstellbar
- Telegram zusätzlich zur Eingabe aus dem Stall (`/besamung Emma`, `/status` …)
- Optionaler Passwortschutz, Update-Prüfung, Update per `/update` bzw. Knopf

**Betriebsarten**

| Betriebsart | Für wen | Update |
|---|---|---|
| Windows-exe (auch vom USB-Stick) | Einsteiger, ohne Server | Prüfung gegen Release → `update.bat` |
| Raspberry Pi / Docker | Dauerbetrieb, Morgenmeldung 24/7 | Prüfung gegen Code-Stand → `/update` oder Knopf |
| Zugriff per Tailscale | von unterwegs, iPad/Handy | — |

**Laufende Installationen**
- **hauspi (Stefan):** Docker, Tailscale Funnel aktiv. Derzeit **Testbetrieb Vinzenz** im Ordner `data`; Stefans Demo geparkt in `data_demo`. Bewusst ohne Passwort (Testphase) → siehe [Offene Punkte](#5-offene-punkte).

---

## 2. Entwicklungsverlauf

| Datum | Schritt | Inhalt |
|---|---|---|
| 25.03.2026 | **v2.0** „Tierkalb" | Web-App mit Einrichtungs-Assistent, Flask, Telegram |
| 27.05.–01.06. | **v3.0** | Überarbeitung; Telegram `/status` und Eingabe aus dem Stall; Bedienungsanleitung; Spendenseite; Update-Skripte; Datenbank bleibt bei Updates erhalten (Bind-Mount) |
| 01.–02.06. | **v3.1** | Schlüssel-Fix, gemerkter Betrieb, PWA, Besamungskosten, Erinnerung Trächtigkeitskontrolle, einzelner Betrieb lädt automatisch |
| 03.06. | **v3.2** | Kosten direkt beim Ereignis, Statistik nach Tierart, männliche Tiere aus Brunft-Logik ausgenommen |
| 04.06. | **v3.3** | Hühner entfernt, Besamungs-Statistik, Impf-Erinnerung, Brunft-Warnung 7 Tage; Zeitzonen-Fix |
| 10.–11.06. | **Umbenennung → HerdenPilot** | Neuer Name; Windows-exe per GitHub Actions; Impf-Erinnerung entschärft; Installationsanleitung neu |
| 22.–24.06. | Online & Kanäle | Passwort-Login; Fly.io vorbereitet (später verworfen, E04); **Multi-Kanal-Benachrichtigungen** |
| 28.07. | Updates I | Update-Prüfung (Browser, `/version`), `update.bat` für die exe |
| 18.11. | Updates II & Feinschliff | Passwort aus `.env`; **Meldezeit einstellbar**; **Passwort in den Einstellungen**; **`/update` per Telegram/Knopf** + Pi-Setup-Skript; Cookie-Fix; Update-Prüfung gegen Code-Stand; `.dockerignore`; Formular-Fix Einstellungen; diese Roadmap |
| 19.11. | Bedarfsklärung | Gespräch mit Vinzenz: keine Tierliste, Stammbaum verfügbar → E14; Testbetrieb mit Erfassung von Hand. LfL-Bullenliste (GZL) an echten Daten geprüft → E15 |
| 20.11. | Fruchtbarkeits-Ablauf | Fragebogen 2 beantwortet (Fleckvieh). **Termine nach der Besamung**: Tag 21 Stierigkeit → nachbesamen, Tag 28 Trächtigkeitsuntersuchung mit Ergebnis, Kalbung nach 290 Tagen; Terminliste oben im Dashboard, in `/status` und in der Morgenmeldung; `/tk Emma ja/nein`; Fristen je Tierart in den Einstellungen; Impfung läuft unter Tierarzt (E16, E17). **Bedienungsanleitung in der App** (Menü → Anleitung), überarbeitet und nach Aufgaben gegliedert (E18). **Reiter Kühe · Färsen · Kälber · Stiere**, Färse wird bei der ersten Geburt automatisch Kuh (E19) |
| 02.12. | Bullenliste & Erinnerungen | **LfL-Bullenliste einlesen** (alle 6 Rassen, 20.322 Bullen), Bulle bei der Besamung und Vater am Tier mit Vorschlägen, Bullenseite mit Zuchtwerten und Vaterlinie, Nummer aus Besamungs-Notizen übernommen (E15 Stufe 1). **Eigene Erinnerungen** je Tier, z. B. Zysten-Kontrolle, auch per Telegram (E20). iPhone-Upload-Fix. **Trockenstellen 60 Tage vor der Kalbung** im Ablauf (E21). **Bullen-Auswahlliste** (zuletzt verwendet, eigene Stiere, LfL-Suche) statt Browser-Vorschlägen; Fehler „None“ in Ohrmarke/Notiz behoben |
| 05.12. | Eigenes Gerät für Vinzenz | Checkliste **EINRICHTUNG-PI.md** (Hardware A/B/C mit ehrlichen Preisen, Einrichtung, Tailscale, Datenumzug, Übergabe), Skript **daten-uebernehmen.sh**, Setup-Skript mit Hinweis auf Key Expiry (E22). **Datensicherung**: nächtlich lokal, per Telegram, Abholen über Tailscale, Wiederherstellen in der App; Docker-Protokolle begrenzt (E23) |

Details zu jedem Schritt: `git log` bzw. die Commit-Liste auf GitHub.

---

## 3. Entscheidungen

Jede Weichenstellung mit **Warum**, **Verworfenes** und **Rückweg**. Verworfene Entscheidungen bleiben stehen — mit Status.

### E01 — Name „HerdenPilot" · *10.06.2026 · gilt*
- **Warum:** „Tierkalb" zu eng und wenig griffig. Positionierung: *professionelles Herdenmanagement ohne teure Lizenzen.*
- **Rückweg:** reine Text-/Oberflächenänderung (Commits `556bd5e`, `f4c17d3`, `8d2e36d`, `a1f89f4`).

### E02 — Brunft und Zucht vor Gesundheit · *11.06.2026 · gilt*
- **Warum:** Kernzweck ist das Brunft-Tracking. Die Impf-Erinnerung listete jedes nie geimpfte Tier und überdeckte das Wichtige.
- **Entscheidung:** Impf-Erinnerung nur für Tiere mit mindestens einer eingetragenen Impfung.
- **Rückweg:** `database.get_faellige_impfungen` — `JOIN` wieder zu `LEFT JOIN` (Commit `c02f1fb`).

### E03 — Hühner entfernt · *04.06.2026 · gilt*
- **Warum:** passen nicht in die Brunft-/Trächtigkeitslogik, um die sich die App dreht.
- **Rückweg:** Eintrag in `tierarten.py` (Commit `c29333c`).

### E04 — Lokal statt Cloud · *22.06. vorbereitet → 18.11.2026 verworfen*
- **Ausgangslage:** Ein Kollege kam mit dem iPad → Fly.io-Hosting vorbereitet (`fly.toml`, DEPLOYMENT „Variante 4").
- **Verworfen, weil:** wenig Bedarf; Betriebsdaten sollen auf dem Hof bleiben. Fernzugriff stattdessen über **Tailscale** (privat) bzw. **Tailscale Funnel** (öffentlicher Link).
- **Rückweg:** `fly.toml` liegt noch im Repo, Anleitung in DEPLOYMENT.md Variante 4.

### E05 — SQLite bleibt; serverloses Muster (Vercel/Postgres) geprüft, nicht übernommen · *18.11.2026 · gilt*
- **Warum:** Die Morgenmeldung und der Telegram-Empfang sind Dauerprozesse — die passen nicht zu serverlosem Hosting. Bei einem Betrieb und wenigen Nutzern bringt Postgres keinen Vorteil.
- **Option für später:** Der gesamte Datenbankzugriff steckt in `database.py` → ein Wechsel wäre eine Ein-Datei-Änderung (Platzhalter `?`→`%s`, Datumsfunktionen).

### E06 — Drei gleichberechtigte Betriebsarten („Systemoffenheit") · *11.06.2026 · gilt*
- **Warum:** Niemand soll zu einem Weg gezwungen werden. exe für Einsteiger, Docker/Pi für Dauerbetrieb, Tailscale für Zugriff. Mac: über Docker.
- **USB-Stick:** Die exe legt ihre Daten neben sich ab → Stick mit exe (+ optional vorbereitetem `data`-Ordner) ist eine mobile Installation.

### E07 — Mehrere Benachrichtigungskanäle · *24.06.2026 · gilt*
- **Warum:** Nicht jeder nutzt Telegram. ntfy.sh braucht kein Konto, E-Mail hat jeder. Alle aktiven Kanäle bekommen dieselbe Meldung.
- **Hinweis:** Nur Telegram kann auch Eingaben aus dem Stall entgegennehmen.

### E08 — Zeit: Europe/Berlin, Meldezeit je Betrieb · *04.06. / 18.11.2026 · gilt*
- **Warum:** Standardzeit des Schedulers war UTC (Meldung kam um 8 statt 6 Uhr). Jetzt fest Europe/Berlin; der Scheduler prüft minütlich, ob die eingestellte Uhrzeit eines Betriebs erreicht ist.

### E09 — Passwortschutz zweistufig · *18.11.2026 · gilt*
- **Entscheidung:** Passwort im Feld *Einstellungen → Zugriffsschutz* (gehasht gespeichert) **oder** in der `.env` auf dem Server. Die `.env` hat Vorrang.
- **Warum:** Das Feld ist bequem; die `.env` ist für **öffentlichen** Zugang (Funnel) robuster, weil sie aus der App heraus nicht geändert werden kann.

### E10 — Updates je Betriebsart · *28.07. / 18.11.2026 · gilt*
- **exe:** Vergleich mit dem veröffentlichten Release → `update.bat` tauscht die Datei (die laufende exe kann sich nicht selbst überschreiben).
- **Pi/Docker:** Vergleich des laufenden Code-Stands mit GitHub `main` → `/update` oder Knopf legt eine Anforderung ab, ein **systemd-Dienst auf dem Pi** baut neu (der Container kann sich nicht selbst neu bauen).
- **Bewusst nicht:** unbeaufsichtigtes Auto-Update — ein fehlerhaftes Update könnte den Betrieb unbemerkt lahmlegen.
- **Sicherheitsnetz:** Schlägt der Neubau fehl, läuft die bisherige Version weiter; Telegram meldet den Fehler.

### E11 — Ein Betrieb pro Datenbank · *18.11.2026 · gilt*
- **Warum:** einfach und robust; die App wählt den einzigen Betrieb automatisch.
- **Konsequenz:** Wechsel zwischen Betrieben durch Umbenennen des `data`-Ordners. Mehrere Nutzer in Telegram über eine **Gruppe**. Echte Mandantenfähigkeit wäre ein größerer Umbau.

### E12 — Hardware für Dauerbetrieb · *18.11.2026 · Empfehlung*
- Pi statt exe nur, wenn die Morgenmeldung **24/7** gewünscht ist (PC ist nachts aus).
- Raspberry Pi 4/5 (4 GB), **offizielles Netzteil**, **SSD-Boot** statt SD-Karte, Kühlgehäuse, LAN-Kabel; optional kleine USV.

### E13 — Erst Bedarf klären, dann bauen · *18.11.2026 · gilt*
- **Warum:** Zucht-Ausbau und Import sonst an Vinzenz' tatsächlichem Bedarf vorbei → viele halbe Versionen.
- **Nächster Schritt:** Gespräch nach [Leitfaden](#7-gesprächsleitfaden-vinzenz).
- **Ergebnis 19.11.:** Gespräch geführt → E14.

### E14 — Kein Bestandsimport; Stammbaum als erster Import-Kandidat · *19.11.2026 · gilt, Import-Reihenfolge ersetzt durch E15*
- **Ausgangslage:** Vinzenz' Herde liegt nur analog vor, eine Tierliste gibt es nicht. Ein Stammbaum lässt sich aber herunterladen.
- **Entscheidung:** Tiere werden **von Hand** erfasst (mit Ohrmarke). Erster Import-Kandidat ist der **Stammbaum**. Der Bestandsimport ist zurückgestellt.
- **Warum:** Wir bauen nur, wofür es echte Daten gibt (E13). Der Stammbaum füllt sofort die Abstammung, und genau darauf baut der Zucht-Ausbau auf.
- **Abhängigkeit:** Für den Stammbaum-Import braucht die Datenbank zuerst die Felder **Mutter, Vater und Rasse** (Zucht A). Das Format des Downloads entscheidet über den Aufwand: CSV/Excel ist gut machbar, PDF deutlich schwieriger.
- **Rückweg:** keiner nötig, es ist bisher nichts gebaut.

### E15 — Erster Import: LfL-Bullenliste (GZL), alle Rassen · *19.11.2026 · Stufe 1 gebaut 02.12.2026*
- **Ausgangslage:** Die LfL Bayern veröffentlicht die **Gesamtzuchtwert-Liste (GZL)** als ZIP mit einer Excel-Datei pro Rasse (Stand der geprüften Datei: 08/2026). Enthalten sind 20.322 Bullen (Fleckvieh 13.938, Braunvieh 5.262, Grauvieh 405, Pinzgauer 298, Gelbvieh 219, Vorderwälder 200). Pro Bulle: Nummer, Name, Rasse, Geburtsjahr, **Vater und Muttervater** (Name und Nummer) sowie die Zuchtwerte mit Sicherheit.
- **Entscheidung:**
  - Der Nutzer lädt das ZIP **selbst** in HerdenPilot hoch. **Alle Rassen** werden geladen, ein neuer Import überschreibt über die Bullennummer, der Stand der Liste wird angezeigt.
  - Bei der Besamung wird der Bulle **aus der Liste gewählt**, das Kalb bekommt ihn automatisch als Vater.
  - Die **Vaterlinie** wird verfolgt, solange die Bullen in der Liste stehen.
  - **Keine Versionshistorie** der Liste. Stattdessen ein **Schnappschuss** der wichtigsten Werte bei jeder Besamung („warum habe ich damals diesen Bullen genommen?").
- **Warum:** Die Liste ist öffentlich und sofort verfügbar, ein Stammbaum von Vinzenz muss erst beschafft werden. Sie füllt die **Vaterseite** des Stammbaums ohne Eintippen.
- **Geprüft an den echten Daten:** Einlesen aller Rassen in 4 s (auf dem Pi geschätzt etwa 30 s). Bei 63 % der Bullen steht der Vater selbst in der Liste, beim Muttervater sind es 45 %. Die Vaterlinie reicht im Schnitt 2,5 Generationen tief, maximal 9, zum Beispiel MILCHLUX → Milchwerk → Moser → Meter → Maestro → Mahango → Mungo → Manitoba.
- **Zu beachten:**
  - Jede Rassen-Datei hat **leicht andere Spalten** (z. B. „Rasse" oder „R.", Exterieurwert nur bei Braunvieh). Der Import erkennt die Spalten deshalb über die Überschrift.
  - Die Bedeutung der Abkürzungen vor dem Anzeigen mit der **Legende der LfL** abgleichen.
  - Die Datei kommt **nicht ins Repo**.
- **Grenze:** Die **Mutterseite** (Mutter, Großmutter) liefert die Liste nicht. Sie stammt aus der eigenen Erfassung und später gegebenenfalls aus einem Stammbaum (E14).
- **Bau in zwei Stufen:**
  - Stufe 1: Import, Bullensuche bei der Besamung, Vater am Tier
  - Stufe 2: Stammbaum-Ansicht, Schnappschuss, Verknüpfung mit der Mutter
- **Rückweg:** Es ist noch nichts gebaut. Später: Die Bullen-Tabelle ist eigenständig, ohne sie fallen nur Suche und Vaterlinie weg, die eigenen Einträge bleiben.
- **Ergänzung 20.11. — Vater des Kalbs automatisch:**
  - Bei der **Geburt** fragt die App „Kalb anlegen?“. Mutter = die Kuh, Vater = Bulle der **letzten Besamung vor der Geburt** (nach einer Nachbesamung zählt die letzte).
  - **Plausibilitäts-Check:** Liegt zwischen dieser Besamung und der Geburt nicht ungefähr die Tragzeit (± etwa 14 Tage), wird der Vater als **„unsicher, bitte prüfen“** markiert statt still übernommen.
  - **Sonderfälle:**
    - ohne eingetragene Besamung (Natursprung): Vater von Hand, auch ein Stier aus der eigenen Herde
    - Zwillinge: dieselben Eltern
    - immer von Hand korrigierbar
  - **Übernahme vorhandener Daten:** Vinzenz schreibt den Bullen bis dahin in die **Notiz** der Besamung, möglichst mit Bullennummer. Beim Bau wird eine erkannte Nummer automatisch in das neue Feld übernommen. Ein Name allein wird nur vorgeschlagen.
  - **Abgrenzung:** Die App leitet den Vater aus den Einträgen ab, das ist keine offizielle Abstammung. Maßgeblich bleiben Besamungsschein und Zuchtverband.


### E16 — Fruchtbarkeits-Ablauf nach der Besamung als Terminliste · *20.11.2026 · gilt*
- **Ausgangslage:** Vinzenz' Ablauf ist: Besamung → **Tag 21** auf Stierigkeit achten (stierig = nachbesamen) → **Tag 28** Trächtigkeitsuntersuchung (TU) → trächtig: Kalbung. Die App hielt eine Kuh dagegen **sofort nach der Besamung für trächtig**. Die Kontrolle am Tag 21 fehlte, und die TU stand nur im Telegram.
- **Entscheidung:**
  - Neue Datei `fruchtbarkeit.py` berechnet je Kuh Stand und Termine. Dashboard, Tierseite, `/status` und Morgenmeldung nutzen dieselbe Logik.
  - **Terminliste oben im Dashboard:** überfällig, heute, nächste 7 Tage, später.
  - Neuer Eintrag **TU-Ergebnis** (trächtig/nicht trächtig), per Telegram `/tk Emma ja|nein`. Kosten einer TU laufen als Tierarzt-Kosten.
  - Werte je Tierart unter **Einstellungen → Tierarten & Fristen** änderbar. Rinder: Brunftzyklus 21, TU-Tag 28, Tragzeit **290** (Fleckvieh).
- **Regeln im Detail:**
  - Eine Brunft frühestens 5 Tage nach der Besamung zählt als „wieder stierig“. Brunft und Besamung am selben Tag lösen also nichts aus.
  - „Nachbesamen“ gilt 2 Tage lang, danach wird die nächste Brunft erwartet.
  - Ist bis Tag 35 kein TU-Ergebnis da: „Ergebnis fehlt“. Ab Tag 60 ohne Ergebnis gilt die Kuh als „vermutlich trächtig“. Das ist wichtig, damit nachgetragene ältere Besamungen sinnvoll erscheinen.
  - Nach „nicht trächtig“ läuft der Brunftrhythmus ab der Besamung weiter (z. B. Tag 42), nicht ab dem Untersuchungstag.
- **Bestehende Daten:** Die Rinder-Tragzeit wird einmalig von 280 auf 290 umgestellt. Danach gilt der Wert aus den Einstellungen, auch nach Neustarts.
- **Noch zu bestätigen in der Praxis:** 21/28/290 und die Fenster. Falls nötig, in den Einstellungen oder in `fruchtbarkeit.py` anpassen.
- **Rückweg:** `git revert` des Commits. Die Datenbank bleibt verträglich: Die neue Spalte `tk_tag` wird von älteren Versionen ignoriert, TU-Einträge erscheinen dort als „Sonstiges“.

### E17 — Impfung läuft unter Tierarzt, keine eigene Impf-Erinnerung · *20.11.2026 · gilt*
- **Warum:** Wunsch von Vinzenz. Das Dashboard soll sich auf Brunft und Trächtigkeit konzentrieren (vgl. E02).
- **Entscheidung:** „Impfung“ ist kein eigener Ereignis- und Kostentyp mehr. Sie wird als **Tierarzt** eingetragen, Details in die Notiz. `/impfung Emma` bleibt als Kurzbefehl und legt einen Tierarzt-Eintrag „Impfung“ an. Ältere Impf-Einträge bleiben sichtbar. **Die automatische Impf-Erinnerung entfällt.**
- **Rückweg:** Die Datenbankfunktion `get_faellige_impfungen` ist noch vorhanden. Wird die Erinnerung doch gebraucht, wäre der bessere Weg ein Häkchen „Impfung“ am Tierarzt-Eintrag.

### E18 — Bedienungsanleitung in der App, aus einer einzigen Quelle · *20.11.2026 · gilt*
- **Ausgangslage:** `ANLEITUNG.md` gab es schon, aber nur im Repo. Vinzenz hätte sie nicht gefunden, und sie war teilweise veraltet.
- **Entscheidung:**
  - Neuer Menüpunkt **„Anleitung“** (`/anleitung`). Er zeigt `ANLEITUNG.md` als Webseite an.
  - Es bleibt **eine einzige Quelle**: Wird die App geändert, wird die Anleitung im selben Commit mitgeändert, und mit dem Update ist sie automatisch aktuell. Sie funktioniert auch ohne Internet.
  - Die Anleitung ist **nach Aufgaben gegliedert**. Herzstück ist „Kuh wurde besamt – was jetzt?“. Neu sind die Kapitel Dashboard/Termine, Einstellungen und Updates.
- **Technik:** Paket `markdown` mit den Erweiterungen Tabellen, `sane_lists` und Inhaltsverzeichnis. Die Anker werden wie bei GitHub gebildet, damit die Links auf beiden Seiten passen. In der Windows-exe wird `ANLEITUNG.md` mit eingepackt.
- **Schreibregel für `ANLEITUNG.md`:** vor jeder Liste eine Leerzeile, Unterlisten mit **4 Leerzeichen** einrücken. Sonst stimmt die Darstellung in der App nicht, auch wenn GitHub sie richtig zeigt.
- **Rückweg:** Menüpunkt und Route entfernen, die Datei bleibt.

### E19 — Kategorien Kuh / Färse / Kalb / Stier mit Reitern · *20.11.2026 · gilt*
- **Ausgangslage:** Vinzenz hat die Färsen eingetragen, die im Winter besamt werden. Sie standen mit den Kühen in einer Liste.
- **Abstimmung mit Stefan:**
  - Begriff **„Färsen“**
  - **Feld und Automatik:** Kategorie am Tier. Bei einer Geburt wird eine Färse automatisch zur Kuh.
  - Ein Kalb wechselt **nur von Hand**, ohne Altersgrenze.
  - Eigener Reiter **„Stiere“**
- **Umsetzung:**
  - Neue Spalte `tiere.kategorie`. Bestehende Tiere werden beim Update eingeordnet: weiblich = Kuh, männlich = Stier. **Färsen stellt Vinzenz einmal von Hand um.**
  - Im Formular gibt es nur passende Optionen: männlich nur Kalb oder Stier.
  - Im Dashboard die Reiter Alle · Kühe · Färsen · Kälber · Stiere mit Anzahl. Der zuletzt gewählte Reiter bleibt im Browser gespeichert.
  - **Färsen** bekommen dieselben Besamungs-Termine wie Kühe, **Kälber und Stiere** gar keine.
  - Telegram: `/neues_tier Resi Färse` (auch Kuh, Kalb, Stier), `/tiere` gruppiert nach Kategorie, bei der ersten Geburt der Hinweis „steht jetzt bei den Kühen“.
  - Kategorie auch im CSV- und PDF-Export
- **Grenze:** Die Begriffe sind auf Rinder zugeschnitten. Bei anderen Tierarten erscheinen sie ebenfalls, solange nur Rinder genutzt werden, ist das unkritisch.
- **Lehre:** Die globale Menüfarbe (weiß) hat die Reiter-Beschriftung unsichtbar gemacht. Erst im Bildschirmfoto aufgefallen, deshalb eigene Farbe für die Reiter.
- **Rückweg:** `git revert`. Die Spalte `kategorie` wird von älteren Versionen ignoriert.

### E20 — Eigene Erinnerungen je Tier · *02.12.2026 · gilt*
- **Anlass:** Eine Kuh hatte eine Zyste. Die Nachkontrolle passt in keinen festen Ablauf.
- **Entscheidung (mit Stefan abgestimmt):** Eine Erinnerung besteht aus **Datum und Text**, ohne Wiederholung. Man legt sie am Tier an („in … Tagen“ oder Datum) oder per Telegram (`/erinnern Emma 10 Zyste kontrollieren`). Sie erscheint in der Terminliste, in `/status` und in der Morgenmeldung. Ist sie fällig und noch offen, steht sie unter „Überfällig“. Abhaken am Tier („Erledigt“) oder mit `/erledigt Emma`.
- **Später möglich:** wiederholende Erinnerungen (z. B. Klauenpflege halbjährlich), wenn Bedarf da ist.
- **Rückweg:** Die Tabelle `erinnerungen` ist eigenständig. Ohne sie entfallen nur die Einträge, der Rest läuft weiter.

### E15, Stufe 1 — umgesetzt am 02.12.2026
- **Einlesen** unter Einstellungen → LfL-Bullenliste. Im Test mit der echten Datei: 20.322 Bullen in etwa 7 s, auf dem Pi rechne ich mit bis zu einer Minute. Ein erneutes Einlesen überschreibt je Nummer, es entstehen keine Doppelten. Der Stand kommt aus dem Datum im ZIP (08/2026), der Rassenname aus dem Dateinamen.
- **Bulle bei der Besamung und Vater am Tier:** Vorschläge ab 2 Buchstaben, freie Eingabe bleibt möglich (eigener Stier). Telegram: `/besamung Emma Milchlux`. Bei mehreren Bullen gleichen Namens wird nicht geraten, die App bittet um Auswahl in der App.
- **Bullenseite:** Gesamt-, Milch-, Fleisch- und Fitnesswert mit Sicherheit, Vater, Muttervater, Vaterlinie. Alle übrigen Werte stehen unverändert mit den LfL-Abkürzungen darunter. Die Bedeutung der übrigen Abkürzungen ist noch nicht geprüft, deshalb werden sie nicht übersetzt.
- **Übernahme:** Eine Bullennummer in der Notiz einer Besamung wird übernommen. Der Name wird nach dem Einlesen ergänzt.
- **Neue Pakete:** `openpyxl` zum Lesen der Excel-Dateien
- **Offen für Stufe 2:** Kalb bei der Geburt anlegen mit automatischem Vater (Regel „letzte Besamung“ plus Plausibilitäts-Check), Mutter verknüpfen, Schnappschuss der Zuchtwerte bei der Besamung, Stammbaum-Ansicht am Tier, Inzucht-Warnung.

### E21 — Trockenstellen im Ablauf · *02.12.2026 · gilt*
- **Anlass:** Wunsch von Vinzenz: 60 Tage vor der Kalbung soll die Info kommen, dass die Kuh trockengestellt werden muss.
- **Entscheidung:**
  - Termin **„Trockenstellen“** = erwartete Kalbung minus 60 Tage. Gilt für bestätigt und vermutlich trächtige Tiere, **nur Kühe**, nicht Färsen (die werden noch nicht gemolken).
  - Neues Ereignis **„💧 Trockengestellt“**, per Telegram `/trocken Emma`. Danach verschwindet der Termin, der Stand zeigt „trockengestellt am …“. Ist der Tag vorbei und nichts eingetragen, steht der Termin unter **Überfällig**.
  - Die Frist ist je Tierart in den Einstellungen änderbar (Rinder 60). Leer = kein Termin, gespeichert als 0, damit es auch nach einem Neustart aus bleibt.
- **Rückweg:** Frist leer lassen (sofort) oder `git revert`. Die Spalte `trocken_tage` ignorieren ältere Versionen.

### E22 — Eigenes Gerät je Betrieb, vom Admin fertig eingerichtet · *05.12.2026 · gilt*
- **Entscheidung:** Vinzenz bekommt ein eigenes Gerät, das Stefan bei sich fertig einrichtet. Vinzenz steckt nur LAN und Strom ein. **Keine IP-Anpassung:** Der Zugriff läuft über Namen (`herdenpilot.local`, Tailscale-Name, Funnel-Adresse), Telegram ohnehin übers Internet.
- **Hardware:** drei Varianten mit ehrlichen Preisen (die frühere Schätzung „ca. 150 € mit SSD“ war zu niedrig):
  - A: Pi-Set mit Dauerbetrieb-SD-Karte, ca. 150–170 €
  - B: Pi mit SSD, ca. 190–240 €
  - C: gebrauchter Mini-PC mit SSD, ca. 80–150 €
- **Tailscale im Netz des Admins,** **Key Expiry abgeschaltet** (Lehre aus dem Ausfall am 04.12.)
- **Datenumzug** mit `daten-uebernehmen.sh`. Das Skript hält das alte Gerät an, damit derselbe Telegram-Bot nicht doppelt läuft, sichert die bisherigen Daten und nimmt keine Update-Steuerdateien mit. Getestet mit nachgebildetem SSH/SCP. Ein Test mit zwei echten Geräten steht noch aus.
- **Rückweg:** Die Daten bleiben auf dem alten Gerät erhalten (nur angehalten bzw. umbenannt).

### E23 — Datensicherung in drei Stufen, Wiederherstellen in der App · *05.12.2026 · gilt*
- **Ziel:** Die Arbeit vieler Jahre darf weder durch eine defekte Speicherkarte noch durch Diebstahl oder Brand verloren gehen.
- **Inhalt einer Sicherung:** gzip-komprimierte Kopie der Datenbank, erstellt über die Sicherungs-Funktion von SQLite (stimmig auch im laufenden Betrieb). **Ohne LfL-Bullenliste** (öffentlich, groß, neu einlesbar). Eine Testsicherung war etwa 2 KB groß.
- **Drei Stufen:**
  1. **Nächtlich um 2:15 auf dem Gerät** (`data/sicherungen`, die letzten 14). Hilft bei Fehlbedienung, nicht bei Kartenausfall.
  2. **Per Telegram** als Datei in den Chat des Betriebs, wöchentlich (Standard, sonntags, ohne Ton), täglich oder aus. Für den Versand enthält die Sicherung nur diesen Betrieb.
  3. **Abholen über Tailscale** durch den Admin (`sicherung-abholen.sh`, per cron). Aufbewahrung: die neuesten 30 täglich, je Monat eine dauerhaft. Warnung, wenn seit 2 Tagen keine neue Sicherung entstanden ist. Auch auf dem Mac lauffähig.
- **Wiederherstellen:** Einstellungen → Datensicherung → Datei prüfen (Vorschau: Betrieb, Tiere, Einträge, Datum) → bestätigen. Der vorige Stand wird automatisch gesichert, die Bullenliste bleibt erhalten, Sicherungen älterer Versionen werden nachgerüstet.
- **Getestet:** falsche, abgeschnittene und fremde Dateien werden abgelehnt, Sicherung einer älteren Version eingespielt, Nachtlauf mit Aufbewahrung und Telegram-Rhythmus, Abholen mit nachgebildetem SSH (mehrfach, leer, veraltet).
- **Beachten:** Die Sicherung enthält auch die Einstellungen, also Telegram-Token und E-Mail-Zugang. Wer die Datei hat, hat diese Zugänge. Die Dateien deshalb nicht weitergeben.
- **Docker-Protokolle** auf 3 × 5 MB begrenzt, das schont die Speicherkarte.
- **Rückweg:** Telegram-Versand auf „aus“, cron-Zeile entfernen. Die Sicherungen selbst schaden nicht.
---

## 4. Fehler & Lehren

| Datum | Fehler | Ursache | Lösung | Lehre |
|---|---|---|---|---|
| 04.06. | Morgenmeldung 8:00 statt 6:00 | Scheduler lief in UTC | Zeitzone Europe/Berlin (`1de9975`) | Zeitzonen immer ausdrücklich setzen |
| 11.06. | Impf-Erinnerung listet ganze Herde | „nie geimpft" galt als fällig | nur bereits geimpfte Tiere (`c02f1fb`) | Nebenwarnungen dürfen den Hauptzweck nicht überdecken |
| 18.11. | Einrichtungsseite, obwohl ein Betrieb da ist | Browser merkte sich die ID des alten Betriebs (nach `data`-Tausch) | gemerkte IDs werden geprüft (`34901b2`) | Datenordner-Tausch als Testfall mitdenken |
| 18.11. | Update-Seite „aktuell", obwohl neuer Code da war | Vergleich mit Release statt Code-Stand | Pi vergleicht mit `main` (`86b044f`) | Prüfung muss zur Update-Quelle passen |
| 18.11. | `.env` (Passwort) und `data` landeten im Docker-Image | keine `.dockerignore` | `.dockerignore` (`86b044f`) | — |
| 18.11. | „Speichern" wirkungslos, sobald Telegram eingerichtet war | Testmeldung-Knöpfe als Formular im Formular | Knöpfe mit `formaction` (`4714d28`) | **im echten Browser klicken**, nicht nur Code lesen |
| 20.11. | Kuh galt direkt nach der Besamung als trächtig, keine Kontrolle am Tag 21 | Vereinfachte Annahme „Besamung = trächtig“ | Fruchtbarkeits-Ablauf (E16) | Fachlichen Ablauf beim Praktiker erfragen, nicht annehmen |
| 05.12. | Abgeschnittene Sicherungsdatei führte zum Absturz statt zu einer Meldung | gzip meldet „Datei zu kurz“ als EOFError, abgefangen war nur OSError | alle gzip-Fehler abfangen, verständliche Meldung | Fehlerfälle mit kaputten Dateien gezielt testen |
| 04.12. | hauspi von unterwegs nicht erreichbar | Tailscale hatte das Gerät nach 180 Tagen abgemeldet (Key Expiry) | `sudo tailscale up`, Key Expiry abschalten, Hinweis in Setup-Skript und Anleitung | Bei Servern die Key Expiry gleich beim Einrichten abschalten |
| 02.12. | Beim Bearbeiten eines Tiers wurde in leeren Feldern (Ohrmarke, Notiz) der Text **„None“** gespeichert | Formular gab leere Werte als Python-`None` aus, der Browser schickte das als Text zurück | Formular gibt leere Felder leer aus; vorhandene „None“-Einträge werden beim Update gelöscht | Formulare mit **leeren** Feldern speichern und das Ergebnis prüfen, nicht nur mit ausgefüllten |
| 02.12. | Bullen-Vorschläge erschienen am iPhone nicht als Liste | Browser-`<datalist>` wird auf iOS nur als Leiste über der Tastatur gezeigt, dynamisch nachgeladene Einträge oft gar nicht | eigene Auswahlliste unter dem Feld | Browser-Bordmittel für Bedienung am Handy auf iOS prüfen |
| 02.12. | Am iPhone ließ sich die LfL-Liste nicht auswählen, die Dateien-App öffnete nicht | Upload-Feld mit Dateiendungs-Filter (`accept=".zip,.xlsx"`), damit kommt iOS schlecht zurecht | Filter entfernt, der Server prüft die Datei, dazu ein Hinweis fürs iPhone | Mobile Dateiauswahl **am echten Gerät** testen, das lässt sich hier nicht nachstellen |
| 02.12. | Bullenname fehlte, wenn die Nummer vor dem Einlesen der Liste in der Notiz stand | Nummer wurde sofort übernommen, der Name erst beim Einlesen gesucht, aber nur für Einträge ohne Nummer | Namen nach dem Einlesen für alle Einträge mit Nummer ergänzen | Daten können **vor** ihrer Nachschlagequelle entstehen, deshalb beide Reihenfolgen testen |
| 20.11. | Kalbetermine bei Fleckvieh ca. 10 Tage zu früh | Rinder-Tragzeit pauschal 280 Tage | 290 Tage, je Tierart einstellbar (E16) | Rassenunterschiede bei Fristen berücksichtigen |

---

## 5. Offene Punkte

**Als Nächstes**
- [x] ~~Gespräch mit Vinzenz~~, erledigt 19.11. → E14
- [x] ~~hauspi aktualisieren~~, erledigt 19.11.
- [ ] **Vinzenz erfasst seine Tiere von Hand** (die kommenden Tage, mit Ohrmarke)
- [ ] **Vinzenz notiert bei seinen Kühen den Vater**, soweit bekannt (aus seinen Unterlagen). Damit lässt sich nach E15 die Vaterlinie ableiten.
- [ ] Stammbaum der Kühe (Mutterseite) bei Vinzenz erfragen, Format klären (CSV, Excel oder PDF?)
- [x] ~~Antworten auf Fragebogen 2~~: Fleckvieh, Ablauf 21/28 → E16, E17 (20.11.)
- [ ] **Vinzenz testet den neuen Ablauf** am Wochenende bei der Ersterfassung. Rückmeldung: Stimmen 21/28/290 und die Fenster?
- [ ] Offen zur Entscheidung: **Abstammungs-Felder vorab** (Rasse frei, Vater als eigenes Tier/Bulle/frei, Mutter, Muttervater), damit die Erst-Erfassung vollständig wird. Passt zu jeder Antwort.
- [ ] Freigabe für den Bau von E15, Stufe 1. Fleckvieh steht in der LfL-Liste (13.938 Bullen), der Nutzen ist also gegeben. Am besten nach dem Wochenend-Test.

**Verbesserungen**
- [ ] Optional: Anleitung als **PDF zum Ausdrucken** (für den Stall)
- [ ] **Update-Prüfung soll nur Programm-Änderungen zählen** (seit 19.11. bekannt). Bisher meldet sie auch reine Dokumentations-Commits (z. B. `ROADMAP.md`) als „neue Änderungen verfügbar“. Das verleitet zu Updates ohne Nutzen, die App ist dabei kurz weg, und der Telegram-Nutzer bekommt eine Meldung.
  *Lösung:* Über GitHub die geänderten Dateien prüfen. Betrifft ein Commit nur `*.md` oder Dokumentation, wird er als „nur Dokumentation, kein Update nötig“ angezeigt und nicht mitgezählt. Der Knopf bleibt als „Trotzdem aktualisieren“ erhalten. Gilt für Seite und `/version`.

**Sicherheit / Aufräumen**
- [ ] **hauspi ist per Funnel ohne Passwort öffentlich erreichbar.** Nach der Testphase: Passwort setzen (E09) oder `tailscale funnel off`
- [ ] Erstes GitHub-Release `v1.0` veröffentlichen (für exe-Download und Release-Prüfung)
- [ ] `templates/pro.html` entfernen — altes „Pro/Lizenz"-Template, ohne Route, widerspricht der Positionierung
- [ ] Fly.io aus Repo und Anleitung entfernen? (E04)

**Beschlossen, wartet auf Freigabe zum Bau**
- [ ] **E15, Stufe 1:** GZL-Import, Bullensuche bei der Besamung, Vater am Tier
- [ ] **E15, Stufe 2:** Stammbaum-Ansicht, Schnappschuss, Mutter-Verknüpfung
- [ ] Weitere Zucht-Erfassung (Zucht A), Statistik-Ausbau (Zucht B), Layout

**Wartet auf Daten**
- [ ] Import des Kuh-Stammbaums (Mutterseite), sobald eine Datei von Vinzenz vorliegt (E14)

**Zurückgestellt**
- [ ] Bestandsimport. Es gibt keine Tierliste (E14).
- [ ] Recherche Datenquellen Deutschland/Bayern. Erst nötig, wenn ein Import über den Stammbaum hinaus ansteht.

---

## 6. Ideen-Speicher

Gesammelte Ideen mit Einschätzung. Umsetzung erst nach Bedarfsklärung (E13).

### Import
- **Allgemeiner Import** (Excel/CSV) mit Spaltenzuordnung — einmal „Spalte C = Ohrmarke" festlegen, wird gemerkt. Zuordnung der Tiere über die **Ohrmarke**.
- **Bestandsliste** importieren statt Tiere einzeln anzulegen — Quelle voraussichtlich **HI-Tier** (zu prüfen).
- **LfL-Bullenliste (GZL)**, öffentlich, alle Rassen → beschlossen als erster Import (E15).
- **Abstammung / Zuchtwerte** vom Zuchtverband — füllt den Stammbaum sofort mehrere Generationen tief.
- **Ordner-Überwachung:** schreibt ein Programm regelmäßig eine Datei, holt HerdenPilot sie selbst ab.
- **Recherche (Deutschland/Bayern):** HI-Tier, LKV Bayern (Milchleistungsprüfung), RDV, regionaler Zuchtverband, Melkroboter-Hersteller (Lely, DeLaval, GEA …) — welche Exporte/Schnittstellen es gibt, in welchem Format, automatisch oder nur von Hand. Schnittstellen sind erfahrungsgemäß oft nur Vertragspartnern offen; Exportdateien sind der realistische Weg.

### Zucht
**A — Erfassung (klein, je früher desto wertvoller)**
- Besamung: Stier (Name, Nummer, Rasse), gesextes Sperma, Besamer oder Natursprung
- Trächtigkeitskontrolle als eigenes Ergebnis „trächtig ja/nein" (statt Umweg über `/brunft`)
- Geburt: Kalb direkt anlegen — Geschlecht, Gewicht, Kalbeverlauf, lebend/tot, Zwilling
- **Automatik:** Kalb bekommt Mutter (die Kuh) und Vater (Stier der letzten Besamung) selbst zugeordnet
- Tier: Mutter, Vater, Rasse; beim Archivieren ein Abgangsgrund
- Stierliste mit Vorschlägen, auch per Telegram, gespeist aus der LfL-Liste (E15)

**B — Statistik, aussagekräftig schon unter einem Jahr**
- Erstbesamungserfolg, Besamungsindex — pro Kuh, Stier, Monat
- Rastzeit, Güstzeit
- Tatsächlicher Brunftzyklus je Kuh (Abweichung = Hinweis für den Tierarzt)
- Kalbeverlauf je Stier, Geschlechterverhältnis, Kalbe-Kalender
- Kosten pro Trächtigkeit
- Jede Kennzahl mit Datenbasis („aus 7 Besamungen"), wählbarem Zeitraum und ehrlichem „noch zu wenig Daten"

**C — wächst über die Jahre**
- Stammbaum je Tier; Töchter-Auswertung je Stier; Kuhfamilien
- Zwischenkalbezeit, Erstkalbealter, Nutzungsdauer

**D — Zuchtwerte der Bullen nutzen (mit E15)**

*Grundsatz:* Der Zuchtwert eines Bullen ist eine **Erwartung**: was seine Nachkommen im Schnitt vererbt bekommen, mit 100 als Rassendurchschnitt. Die eigenen Einträge sind die **Wirklichkeit**. Den Wert hat der Vergleich der beiden.

Sinnvoll:
- **Erwartung gegen Wirklichkeit:** Laut Zuchtwert leichtkalbiger Bulle, und wie verliefen die Kalbungen bei uns? Dasselbe später für Fruchtbarkeit und Nutzungsdauer seiner Töchter. Mit Angabe der Datenbasis, denn bei wenigen Kalbungen pro Bulle streut das stark.
- **Genetischer Trend der Herde:** Der Durchschnitt der Vater-Zuchtwerte nach Geburtsjahr der Kälber. Er zeigt ohne jede Messung, ob die Stierwahl die Herde voranbringt, und ist schon mit wenigen Tieren aussagekräftig.
- **Erwartungswert eines Kalbs** (Abstammungsindex): grob die Hälfte des Vater-Zuchtwerts plus ein Viertel des Muttervater-Zuchtwerts. Das ist ausdrücklich eine **Abschätzung**, keine Zuchtwertschätzung.
- **Hilfe bei der Stierwahl:** für Kalbinnen Bullen mit gutem Kalbeverlauf vorschlagen.
- **Inzucht-Warnung:** Taucht derselbe Vorfahre in der Linie der Kuh und in der Linie des gewählten Bullen auf, wird gewarnt. Dafür muss die Vaterlinie verfolgt werden (E15).

Nicht sinnvoll:
- Die Werte des Bullen als **gemessene Werte** seiner Töchter eintragen. Einzeltiere streuen stark um den Durchschnitt.
- **Eigene Zuchtwerte berechnen.** Das ist Aufgabe der offiziellen Zuchtwertschätzung und braucht Daten aus sehr vielen Betrieben.

**Was am eigenen Tier zu erfassen ist** (die „Wirklichkeit"): Kalbeverlauf, Geburtsgewicht, Ergebnis der Trächtigkeitskontrolle, Brunft und Besamungen, Abgangsgrund. Später kommt die Milchleistung dazu, sobald es dafür eine Datenquelle gibt (z. B. Milchleistungsprüfung beim LKV). Das deckt sich mit Zucht A.

### Weitere Überwachungspunkte beim Rind (vorgeschlagen 02.12.2026, mit Vinzenz zu besprechen)
Die meisten lassen sich als **automatische Termine** aus vorhandenen Einträgen ableiten, wie der Ablauf in E16:
- ~~**Trockenstellen**~~: umgesetzt am 02.12.2026, 60 Tage vor der Kalbung (E21)
- **Abkalbebox / Vorbereitung** ca. 2–3 Wochen vor der Kalbung
- **Puerperalkontrolle** (Gebärmutter nach der Kalbung) ca. 3–5 Wochen nach der Kalbung
- **Freiwillige Wartezeit:** ab wann nach der Kalbung wieder besamt wird (ca. 50–60 Tage), dann Brunftbeobachtung
- **Kalb:** Ohrmarken einziehen und **HI-Tier-Meldung**. Dafür gibt es gesetzliche Fristen (meines Wissens 7 Tage), bitte prüfen. Enthornung im frühen Alter.
- **Wartezeit nach Medikamenten** (Milch/Fleisch): Bis zu welchem Datum darf nicht abgeliefert werden? Rechtlich wichtig.
- **Erstbesamung der Färsen** nach Alter (bei Fleckvieh etwa 15–17 Monate, mit Vinzenz klären)
- **Klauenpflege** und **Entwurmung/Impfungen** als wiederholende Erinnerung (Ausbau von E20)

### Milch (sobald ein Melkstand da ist)
- Import der Melkdaten, Verlauf je Kuh, Herdenschnitt
- **Warnung bei Milchrückgang** in der Morgenmeldung (früher Hinweis auf Erkrankung)

### Layout
- Hauptfarbe wählbar, Hoffoto als Kopfbild (liegt im `data`-Ordner, übersteht Updates)

### Positionierung
HerdenPilot nicht als Ersatz für etablierte Programme, sondern als **Zusammenführer und Erinnerer**: Daten aus den bestehenden Systemen, daraus Warnungen und Auswertungen, die die einzelnen Portale nicht liefern.

---

## 7. Gesprächsleitfaden Vinzenz

**Betrieb**
1. Milchvieh, Mutterkuh, Mast oder gemischt? Wie viele Tiere, welche Rasse?
2. Welche Programme/Portale pflegst du heute (HI-Tier, LKV, Zuchtverband, Tierarzt …) — und was nervt dich daran am meisten?

**Zucht**
3. Wählst du Stiere gezielt aus? Nach welchen Kriterien (Zuchtwerte, Leichtkalbigkeit, Preis)?
4. Was willst du in ein paar Jahren wissen können — z. B. „welcher Stier bringt die besten Töchter"?
5. Besamungstechniker oder eigener Stier? Gesextes Sperma?

**Alltag**
6. Was hat beim Testen gefehlt — und was war überflüssig?
7. Wie trägst du lieber ein: Telegram im Stall, Handy-Browser oder abends am PC?
8. Gibt es eine Datei, die du ohnehin regelmäßig bekommst oder herunterlädst (Tierliste, MLP-Bericht, Abstammung)? **→ Beispiel mitbringen**, gern geschwärzt.

**Ergebnis des Gesprächs (19.11.2026)**
- Eine Tierliste gibt es nicht, die Herde ist nur **analog** erfasst.
- Ein **Stammbaum** lässt sich herunterladen.
- Vinzenz erfasst seine Tiere in den kommenden Tagen von Hand und lädt testweise einen Stammbaum herunter.
- Daraus folgt Entscheidung **E14**.
- *Noch offen aus dem Leitfaden:* Betriebsart und Rasse, Kriterien bei der Stierwahl, bevorzugte Eingabe (Telegram/Browser). → Fragebogen 2

### Fragebogen 2 (verschickt 19.11.2026)

*Warum:* Möglicherweise eine **seltene Rasse**, die nicht in der LfL-Liste steht. Davon hängt ab, ob E15 für Vinzenz Nutzen hat und was zuerst kommt: Inzucht-Warnung, Zuchtwerte oder Kosten.

1. Welche Rasse(n)?
2. Wofür: Milch, Fleisch/Mutterkuh, beides, oder Erhaltungszucht?
3. Wie viele Tiere ungefähr (Kühe, Jungvieh, Stier)?
4. Wie wird belegt: Besamung, eigener Stier (Natursprung) oder beides?
5. Herdbuch/Zuchtverband? Gibt es Abstammungsnachweise, auf Papier oder digital?
6. Sind Vater und Mutter der Kühe bekannt, mit Nummer?
7. Was willst du in 2–3 Jahren aus den Daten wissen? (Inzucht vermeiden, passender Stier, Kalbeverlauf, Kosten …)
8. Wie trägst du am liebsten ein: Telegram im Stall, Handy oder abends am PC?
9. Was hat bisher gefehlt oder genervt?

**Antworten (20.11.2026, teilweise):**
- **Rasse:** Fleckvieh → steht in der LfL-Liste, E15 ist sinnvoll
- **Ablauf nach Besamung:** Tag 21 auf Stierigkeit achten (dann nachbesamen), Tag 28 Trächtigkeitsuntersuchung → E16
- **Tragzeit:** 290 Tage (Fleckvieh)
- **Impfung:** gehört zum Tierarzt, kein eigener Punkt → E17
- **Dashboard:** Die Termine (Stierigkeit, Untersuchung, Kalbung) sind ihm wichtiger als der Rest → E16
- *Noch offen:* Nutzung (Milch/Fleisch), Zahl der Tiere, Natursprung oder Besamung, Herdbuch, bevorzugte Eingabe

**Was davon abhängt:**
- Frage 1 und 5 → Nutzen von E15, Datenquelle Zuchtbuch
- Frage 4 → Vater als eigenes Tier (Natursprung) oder als Bulle
- Frage 2 und 7 → Reihenfolge der Auswertungen
- Frage 8 → Telegram oder Browser zuerst ausbauen

---

## 8. Einen Schritt zurück — so geht's

**Grundsatz:** Nichts löschen, sondern zurücknehmen oder umbenennen — so bleibt jeder Schritt nachvollziehbar.

| Was | Wie |
|---|---|
| Eine Code-Änderung zurücknehmen | `git revert <commit>` — erzeugt einen Gegen-Commit, der Verlauf bleibt erhalten |
| hauspi auf älteren Stand | `cd ~/Tierkalb- && git checkout <commit> && docker compose up -d --build` |
| …und wieder zurück auf aktuell | `git checkout main && docker compose up -d --build` (vorher nötig, sonst klappt `/update` nicht) |
| Windows-exe auf ältere Version | ältere `HerdenPilot.exe` von der Releases-Seite, `data`-Ordner behalten |
| Daten wechseln (z. B. Demo ↔ Test) | Ordner umbenennen: `data` ↔ `data_demo`, vorher `docker compose down` — **nie `rm`** |
| Vor jedem größeren Schritt | in der App **CSV-Export** als zusätzliche Sicherung |

**Datenbank bei Versionswechsel:** Neue Spalten ergänzt HerdenPilot beim Start selbst; ältere Versionen ignorieren zusätzliche Spalten. Ein Schritt zurück ist für die Daten deshalb unkritisch.

---

## 9. Pflege dieses Dokuments

- **Jede Änderung:** Zeile im [Entwicklungsverlauf](#2-entwicklungsverlauf)
- **Jede Weichenstellung:** neue Entscheidung `E14`, `E15` … mit Warum, Verworfenem und Rückweg
- **Rückgängig gemachte Entscheidungen** nicht löschen — Status auf „verworfen" oder „ersetzt durch Exx" setzen
- **Fehler** mit Ursache und Lehre in [Fehler & Lehren](#4-fehler--lehren)
- **Erledigte Punkte** abhaken und mit Datum in den Verlauf übernehmen
