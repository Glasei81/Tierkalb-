#!/usr/bin/env bash
# HerdenPilot — Daten von einem anderen Gerät übernehmen (z. B. vom alten Pi).
#
# Aufruf auf dem NEUEN Gerät, im HerdenPilot-Ordner:
#   bash daten-uebernehmen.sh benutzer@altes-geraet            # übernimmt den aktiven Ordner "data"
#   bash daten-uebernehmen.sh benutzer@altes-geraet data_vinzenz  # oder einen geparkten Ordner
#
# Was passiert:
#   1. Prüft, ob auf dem alten Gerät ~/Tierkalb-/<ordner>/tierkalb.db liegt
#   2. Hält HerdenPilot auf dem alten Gerät an, falls genau dieser Ordner dort aktiv ist
#      (sonst würde derselbe Telegram-Bot auf zwei Geräten laufen und Befehle gingen verloren)
#   3. Sichert die bisherigen Daten hier als data_vor_uebernahme_<datum> (nichts wird gelöscht)
#   4. Kopiert die Daten und startet HerdenPilot hier neu
set -e

QUELLE="$1"
ORDNER="${2:-data}"
if [ -z "$QUELLE" ]; then
  echo "Aufruf: bash daten-uebernehmen.sh benutzer@altes-geraet [ordner]"
  echo "Beispiel: bash daten-uebernehmen.sh pi@hauspi data_vinzenz"
  exit 1
fi
case "$ORDNER" in
  */*|..|.|"") echo "Ungültiger Ordnername: $ORDNER"; exit 1 ;;
esac

cd "$(dirname "$0")"
HIER="$(pwd)"

echo "→ Prüfe Daten auf $QUELLE (~/Tierkalb-/$ORDNER) …"
if ! ssh "$QUELLE" "test -f ~/Tierkalb-/$ORDNER/tierkalb.db"; then
  echo "FEHLER: Auf $QUELLE gibt es ~/Tierkalb-/$ORDNER/tierkalb.db nicht."
  echo "        Ordner prüfen mit:  ssh $QUELLE 'ls ~/Tierkalb-'"
  exit 1
fi

if [ "$ORDNER" = "data" ]; then
  echo "→ HerdenPilot auf $QUELLE anhalten (damit nichts doppelt läuft) …"
  ssh -t "$QUELLE" "cd ~/Tierkalb- && (docker compose stop || sudo docker compose stop)"
  ALT_ANGEHALTEN=1
fi

echo "→ HerdenPilot hier anhalten …"
sudo docker compose stop || true

if [ -f data/tierkalb.db ]; then
  SICHERUNG="data_vor_uebernahme_$(date +%Y%m%d_%H%M%S)"
  echo "→ Bisherige Daten hier gesichert als $SICHERUNG"
  mv data "$SICHERUNG"
fi
mkdir -p data

echo "→ Daten kopieren …"
TMP="$(mktemp -d)"
scp -rq "$QUELLE:Tierkalb-/$ORDNER" "$TMP/"
cp -a "$TMP/$ORDNER/." data/
rm -rf "$TMP"
# Update-Steuerdateien des alten Geräts nicht mitnehmen (sonst startet hier sofort ein Update)
rm -f data/update.request data/update.running data/update.done data/update.failed

echo "→ HerdenPilot hier starten …"
sudo docker compose up -d

echo
echo "============================================"
echo "  ✅ Daten übernommen von $QUELLE ($ORDNER)"
echo "============================================"
if [ -n "$ALT_ANGEHALTEN" ]; then
  echo
  echo "⚠️  Auf $QUELLE ist HerdenPilot jetzt ANGEHALTEN."
  echo "   Dort NICHT einfach wieder starten, sonst läuft derselbe Telegram-Bot doppelt."
  echo "   Andere Daten einsetzen und dann starten, z. B. die eigene Demo:"
  echo "     ssh $QUELLE"
  echo "     cd ~/Tierkalb- && mv data data_uebergeben && mv data_demo data && docker compose up -d"
fi
