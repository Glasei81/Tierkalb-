# HerdenPilot — Gerät für einen Betrieb einrichten

**Checkliste für den Admin.** Du richtest das Gerät bei dir fertig ein, der Landwirt steckt es nur noch an.
Die Adresse muss er nicht anpassen: Der Pi holt sich bei ihm automatisch eine Adresse und ist über seinen **Namen** erreichbar.

---

## 1. Hardware wählen

Grobe Richtwerte, die Preise schwanken. Speicher ist 2025/26 teurer geworden, deshalb vor dem Kauf aktuell vergleichen.

| Variante | Was | ca. Preis | Bewertung |
|---|---|---|---|
| **A — Pi-Set + gute SD-Karte** | Raspberry-Pi-Set (Pi 4 oder 5 mit 4 GB, Gehäuse, Netzteil, SD-Karte). Die beiliegende SD-Karte gegen eine **Dauerbetrieb-Karte** tauschen (SanDisk High/Max Endurance, Samsung Pro Endurance) | 150–170 € | Gut, wenn **Datensicherungen** laufen (siehe 6.) |
| **B — Pi mit SSD** | Pi 5 (4 GB), offizielles Netzteil, Gehäuse mit Platz für eine NVMe-SSD bzw. Pi 4 mit USB-SSD | 190–240 € | Am robustesten mit Pi |
| **C — gebrauchter Mini-PC** | Generalüberholter Büro-Mini-PC (z. B. Lenovo ThinkCentre Tiny, Fujitsu Esprimo Mini, Dell OptiPlex Micro). **SSD, Netzteil und Gehäuse sind dabei** | 80–150 € | Oft das **beste Preis-Leistungs-Verhältnis**. Etwas mehr Strom (ca. 6–15 W statt 4–6 W) |

**Für alle Varianten:**
- Ein **LAN-Kabel** zum Router. Damit heißt es beim Landwirt wirklich „einstecken, fertig“. Bei WLAN brauchst du sein WLAN-Passwort.
- Optional eine kleine **USV** gegen kurze Stromausfälle

---

## 2. Betriebssystem aufspielen

**Raspberry Pi (A/B):** mit dem **Raspberry Pi Imager** am PC
- [ ] Gerät wählen, **Raspberry Pi OS Lite (64-bit)**, Ziel: SD-Karte bzw. SSD
- [ ] In den Einstellungen (Zahnrad bzw. „Einstellungen bearbeiten“):
    - **Hostname:** z. B. `herdenpilot` (daraus wird später `herdenpilot.local`)
    - **Benutzer + Passwort** festlegen und notieren
    - **SSH aktivieren**
    - **Zeitzone:** Europe/Berlin, Tastatur: de
    - **WLAN** nur, wenn beim Landwirt kein LAN-Kabel möglich ist: dann sein WLAN eintragen

**Mini-PC (C):** **Debian 12** (ohne Desktop) installieren, Rechnername `herdenpilot`, SSH-Server mitinstallieren.

---

## 3. HerdenPilot installieren

- [ ] Gerät bei dir ans Netz, per SSH verbinden: `ssh benutzer@herdenpilot.local`
- [ ] Ein Befehl:
    ```bash
    curl -fsSL https://raw.githubusercontent.com/Glasei81/Tierkalb-/main/setup-pi.sh | bash
    ```
    Das installiert Docker, HerdenPilot und das automatische Update und fragt am Ende nach **Tailscale** (mit **j** beantworten).

---

## 4. Tailscale (Zugriff von unterwegs, Fernwartung)

- [ ] Bei der Anmeldung **dein** Tailscale-Konto verwenden. So bleibst du Admin und kannst später per SSH helfen.
- [ ] ⚠️ **Key Expiry abschalten**, sonst meldet Tailscale das Gerät nach 180 Tagen ab:
    login.tailscale.com → **Machines** → `herdenpilot` → **„…“** → **Disable key expiry**
- [ ] Optional **Funnel** (öffentliche Adresse, für den Landwirt ohne eigenes Tailscale):
    ```bash
    tailscale funnel --bg 5000
    tailscale funnel status      # zeigt die Adresse https://….ts.net
    ```
- [ ] Mit Funnel **unbedingt ein Passwort setzen:** in der App unter Einstellungen → Zugriffsschutz, oder dauerhaft in `~/Tierkalb-/.env` als `LOGIN_PASSWORD=…`, danach `docker compose up -d`

---

## 5. Daten übernehmen (falls der Betrieb schon testweise woanders läuft)

Beispiel: Die Testdaten liegen auf deinem `hauspi` im Ordner `data_vinzenz` (oder aktiv in `data`).

- [ ] Auf dem **neuen** Gerät:
    ```bash
    cd ~/Tierkalb-
    bash daten-uebernehmen.sh pi@hauspi data_vinzenz     # geparkter Ordner
    # oder, wenn die Daten dort gerade aktiv sind:
    bash daten-uebernehmen.sh pi@hauspi
    ```
    Übernommen werden alle Tiere, Termine und Einstellungen, **auch sein Telegram-Bot**.
- [ ] ⚠️ **Ein Bot darf nur auf einem Gerät laufen.** Waren die Daten auf dem alten Gerät aktiv, hält das Skript HerdenPilot dort an. Dann dort die eigenen Daten zurückholen, bevor du wieder startest:
    ```bash
    ssh pi@hauspi
    cd ~/Tierkalb- && mv data data_uebergeben && mv data_demo data && docker compose up -d
    ```

Ohne Übernahme startet der Landwirt mit „Betrieb einrichten“ und legt seinen Betrieb neu an.

---

## 6. Datensicherung einrichten

Das Gerät sichert jede Nacht selbst (in `data/sicherungen`) und schickt wöchentlich eine Sicherung in den Telegram-Chat des Landwirts. Für eine **zweite Kopie bei dir** holt dein hauspi (oder dein Mac) die Sicherungen jede Nacht über Tailscale ab:

- [ ] Auf **deinem** Gerät einmalig den Zugang ohne Passwort einrichten:
    ```bash
    ssh-copy-id benutzer@herdenpilot
    ```
- [ ] Probelauf:
    ```bash
    bash ~/Tierkalb-/sicherung-abholen.sh benutzer@herdenpilot
    ```
    Die Sicherungen landen in `~/herdenpilot-sicherungen/herdenpilot/`: die neuesten 30 in `taeglich/`, je Monat eine dauerhaft in `monatlich/`.
- [ ] Jede Nacht automatisch: `crontab -e` und diese Zeile anfügen:
    ```
    30 3 * * * bash $HOME/Tierkalb-/sicherung-abholen.sh benutzer@herdenpilot >> $HOME/herdenpilot-sicherungen/abholen.log 2>&1
    ```
    Entsteht auf dem Gerät 2 Tage lang keine neue Sicherung, steht im `abholen.log` eine Warnung.
- [ ] **Wiederherstellen** geht in der App: Einstellungen → Datensicherung → Sicherung einspielen.

---

## 7. Testen, bevor das Gerät rausgeht

- [ ] Im Browser: `http://herdenpilot.local:5000`. Dashboard und Termine stimmen.
- [ ] **Einstellungen → Telegram → Testmeldung senden**
- [ ] Im Telegram: `/status`. Antwort kommt.
- [ ] **Einstellungen → Auf Updates prüfen.** Zeigt einen Stand (kein Verbindungsfehler).
- [ ] **LfL-Bullenliste** einlesen (Einstellungen → LfL-Bullenliste)
- [ ] **Datensicherung:** Einstellungen → Datensicherung → „Jetzt per Telegram schicken“. Die Datei kommt im Chat an.
- [ ] Gerät einmal **vom Strom nehmen und wieder einschalten**. Nach 1–2 Minuten ist HerdenPilot wieder da.

---

## 8. Übergabe an den Landwirt

**Er muss nur:**
1. Das Gerät mit dem **LAN-Kabel** an seinen Router stecken
2. **Strom** einstecken
3. Nach 1–2 Minuten im Browser `http://herdenpilot.local:5000` öffnen, oder einfach Telegram nutzen

**Gib ihm mit:**
- die Adresse(n): `http://herdenpilot.local:5000` daheim, Funnel-Adresse von unterwegs, dazu das Passwort
- den Hinweis auf **Menü → Anleitung** in der App
- Updates: in Telegram `/update` senden, oder Einstellungen → Auf Updates prüfen → Jetzt aktualisieren

> 💡 `herdenpilot.local` funktioniert am iPhone, Mac und meist auch unter Windows. Falls nicht: Die Adresse steht im Router (z. B. FRITZ!Box → Heimnetz → Netzwerk). Oder einfach die Funnel-Adresse nutzen.

---

## 9. Laufender Betrieb

- **Updates** holt sich das Gerät auf Knopfdruck oder per `/update`. Du kannst sie auch per SSH über Tailscale anstoßen.
- **Datensicherung** läuft automatisch: jede Nacht auf dem Gerät, wöchentlich per Telegram, nachts zu dir (Schritt 6). Ab und zu ins `abholen.log` schauen.
- **Fernwartung:** `ssh benutzer@herdenpilot` über Tailscale

### Wenn das Gerät nicht erreichbar ist
1. **Tailscale-App:** Ist `herdenpilot` online? Wenn nicht und das Gerät läuft: Wurde die **Key Expiry** nicht abgeschaltet? Dann am Gerät `sudo tailscale up` und neu anmelden.
2. **Telegram geht noch?** Dann läuft HerdenPilot, nur der Fernzugriff hakt.
3. **Gar nichts geht:** Strom und Kabel prüfen, Gerät vom Strom nehmen und wieder einschalten.
