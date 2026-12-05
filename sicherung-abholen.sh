#!/usr/bin/env bash
# HerdenPilot — Sicherungen von einem anderen Gerät abholen (z. B. Vinzenz' Pi über Tailscale).
# Läuft auf dem abholenden Gerät (hauspi, Mac, Linux-PC). Holt nur neue Dateien.
#
# Aufruf:   bash sicherung-abholen.sh benutzer@geraet [zielordner]
# Beispiel: bash sicherung-abholen.sh pi@herdenpilot
#
# Aufbewahrung im Zielordner (Standard: ~/herdenpilot-sicherungen/<geraet>/):
#   taeglich/   die neuesten 30 Sicherungen
#   monatlich/  je Monat die erste Sicherung, dauerhaft
#
# Einmalig einrichten (Schlüssel statt Passwort, damit es nachts ohne Eingabe läuft):
#   ssh-copy-id pi@herdenpilot
# Jede Nacht um 3:30 automatisch (crontab -e):
#   30 3 * * * bash $HOME/Tierkalb-/sicherung-abholen.sh pi@herdenpilot >> $HOME/herdenpilot-sicherungen/abholen.log 2>&1
set -euo pipefail

QUELLE="${1:-}"
if [ -z "$QUELLE" ]; then
  echo "Aufruf: bash sicherung-abholen.sh benutzer@geraet [zielordner]"
  exit 1
fi
ZIEL="${2:-$HOME/herdenpilot-sicherungen}/${QUELLE#*@}"
mkdir -p "$ZIEL/taeglich" "$ZIEL/monatlich"
echo "=== $(date '+%d.%m.%Y %H:%M') — $QUELLE ==="

DATEIEN="$(ssh -o BatchMode=yes -o ConnectTimeout=20 "$QUELLE" \
  'ls -1 ~/Tierkalb-/data/sicherungen/ 2>/dev/null | grep -E "^sicherung_[0-9_-]+\.db\.gz$" || true')"
GEHOLT="$ZIEL/.geholt"          # merkt sich abgeholte Dateien (auch wenn sie später aufgeräumt wurden)
touch "$GEHOLT"
NEU=0
for f in $DATEIEN; do
  if ! grep -qxF "$f" "$GEHOLT"; then
    scp -q -o BatchMode=yes "$QUELLE:Tierkalb-/data/sicherungen/$f" "$ZIEL/taeglich/$f.teil"
    mv "$ZIEL/taeglich/$f.teil" "$ZIEL/taeglich/$f"
    echo "$f" >> "$GEHOLT"
    echo "geholt: $f"
    NEU=$((NEU + 1))
  fi
done

# je Monat die erste Sicherung dauerhaft behalten
for f in "$ZIEL"/taeglich/sicherung_*.db.gz; do
  [ -e "$f" ] || continue
  monat="$(basename "$f" | sed -E 's/^sicherung_([0-9]{4}-[0-9]{2}).*$/\1/')"
  if ! ls "$ZIEL"/monatlich/sicherung_"$monat"-* >/dev/null 2>&1; then
    cp -p "$f" "$ZIEL/monatlich/"
  fi
done

# täglich: nur die neuesten 30 behalten
GESAMT="$( (ls -1 "$ZIEL"/taeglich/sicherung_*.db.gz 2>/dev/null || true) | wc -l | tr -d ' ')"
if [ "$GESAMT" -gt 30 ]; then
  ls -1 "$ZIEL"/taeglich/sicherung_*.db.gz | sort | awk -v n=$((GESAMT - 30)) 'NR <= n' | while read -r alt; do
    rm -f "$alt"
  done
fi

ANZ_T="$(ls -1 "$ZIEL"/taeglich/ 2>/dev/null | grep -c '\.db\.gz$' || true)"
ANZ_M="$(ls -1 "$ZIEL"/monatlich/ 2>/dev/null | grep -c '\.db\.gz$' || true)"
echo "neu: $NEU · Bestand: $ANZ_T täglich, $ANZ_M monatlich"

# Warnen, wenn auf dem Gerät seit über 2 Tagen keine neue Sicherung entstanden ist
NEUESTE="$(ls -1 "$ZIEL"/taeglich/sicherung_*.db.gz 2>/dev/null | sort | tail -n 1 || true)"
if [ -n "$NEUESTE" ]; then
  TAG="$(basename "$NEUESTE" | sed -E 's/^sicherung_([0-9]{4})-([0-9]{2})-([0-9]{2}).*$/\1\2\3/')"
  GRENZE="$(date -d '2 days ago' +%Y%m%d 2>/dev/null || date -v-2d +%Y%m%d)"
  if [ "$TAG" -lt "$GRENZE" ]; then
    echo "⚠️  WARNUNG: Die neueste Sicherung ist vom ${TAG:6:2}.${TAG:4:2}.${TAG:0:4} — läuft HerdenPilot auf $QUELLE noch?"
  fi
fi
