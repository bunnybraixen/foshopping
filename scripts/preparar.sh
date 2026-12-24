#!/usr/bin/env bash
# Crea el archivo .env. Solo lee la configuración del servidor: no cambia nada fuera de esta carpeta.
# Uso: ./scripts/preparar.sh [puerto]
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -e .env ]; then
  echo "Ya existe .env; no se ha cambiado nada."
  exit 0
fi

port="${1:-8090}"
[[ "$port" =~ ^[0-9]+$ ]] || { echo "El puerto debe ser un número." >&2; exit 1; }
# La IP del adaptador que sale por el router, sin contar Tailscale (100.x) ni Docker.
lan_ip="$(ip -4 route show default | awk '{print $5; exit}' | xargs -r -I{} ip -4 -o addr show dev {} scope global | awk '{print $4; exit}' | cut -d/ -f1)"
if [ -z "$lan_ip" ]; then
  echo "No pude detectar la IP. Copia .env.example a .env y complétalo a mano." >&2
  exit 1
fi
if [ -n "$(ss -Hltn "sport = :$port")" ]; then
  echo "El puerto $port ya está en uso. Prueba otro: ./scripts/preparar.sh 8091" >&2
  exit 1
fi

umask 077
cat > .env <<EOF
DB_PASSWORD=$(od -An -tx1 -N24 /dev/urandom | tr -d ' \n')
LAN_IP=$lan_ip
APP_PORT=$port
EOF
echo "Listo. La app quedará en http://$lan_ip:$port"
