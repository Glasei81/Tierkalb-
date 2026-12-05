#!/usr/bin/env bash
# HerdenPilot — Einrichtung auf einem frischen Raspberry Pi (oder Debian/Ubuntu)
# Aufruf:  curl -fsSL https://raw.githubusercontent.com/Glasei81/Tierkalb-/main/setup-pi.sh | bash
set -e

REPO_URL="https://github.com/Glasei81/Tierkalb-.git"
TARGET="$HOME/Tierkalb-"

echo "============================================"
echo "  HerdenPilot wird eingerichtet"
echo "============================================"

echo "→ Systempakete aktualisieren …"
sudo apt-get update -y
sudo apt-get install -y git curl

if ! command -v docker >/dev/null 2>&1; then
  echo "→ Docker installieren …"
  curl -fsSL https://get.docker.com | sudo sh
fi
sudo usermod -aG docker "$USER" || true

if [ -d "$TARGET/.git" ]; then
  echo "→ HerdenPilot ist schon vorhanden – hole neuesten Stand …"
  git -C "$TARGET" pull --ff-only
else
  echo "→ HerdenPilot herunterladen …"
  git clone "$REPO_URL" "$TARGET"
fi
cd "$TARGET"
[ -f .env ] || cp .env.example .env
mkdir -p data

echo "→ HerdenPilot bauen und starten (beim ersten Mal einige Minuten) …"
sudo docker compose up -d --build

echo "→ Automatisches Update einrichten …"
sudo bash autoupdate/install-updater.sh

if ! command -v tailscale >/dev/null 2>&1; then
  printf "Tailscale für den Fernzugriff installieren? [j/N] "
  read -r ANTWORT < /dev/tty || ANTWORT="n"
  case "$ANTWORT" in
    j|J|y|Y)
      curl -fsSL https://tailscale.com/install.sh | sh
      sudo tailscale up
      ;;
  esac
fi

NAME="$(hostname)"
IP="$(hostname -I | awk '{print $1}')"
echo
echo "============================================"
echo "  ✅ Fertig!"
echo "  Im Heimnetz:     http://$NAME.local:5000   (oder http://$IP:5000)"
if command -v tailscale >/dev/null 2>&1; then
  TS_IP="$(tailscale ip -4 2>/dev/null | head -1 || true)"
  [ -n "$TS_IP" ] && echo "  Über Tailscale:  http://$TS_IP:5000"
fi
echo "  Updates:         in Telegram /update senden"
echo "============================================"
if command -v tailscale >/dev/null 2>&1; then
  echo
  echo "⚠️  Tailscale meldet Geräte standardmäßig nach 180 Tagen ab."
  echo "   Für diesen Server abschalten:"
  echo "   login.tailscale.com → Machines → $NAME → „…“ → Disable key expiry"
fi
echo
echo "Daten von einem anderen Gerät übernehmen (z. B. vom alten Pi):"
echo "   bash $TARGET/daten-uebernehmen.sh benutzer@altes-geraet [ordner]"
echo "Ausführliche Checkliste: $TARGET/EINRICHTUNG-PI.md"
