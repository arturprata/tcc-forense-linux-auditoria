#!/usr/bin/env bash
# Disponibiliza um script inofensivo para a acao C02 (download de ferramenta simulada).
# O servidor escuta apenas no endereco do hospedeiro na rede host-only (porta 8000).
set -euo pipefail
source "$(cd "$(dirname "$0")" && pwd)/ambiente.conf"
mkdir -p ./servidor_ferramenta && cd ./servidor_ferramenta
printf '#!/bin/sh\necho "ferramenta simulada do experimento (sem efeito)"\n' > ferramenta.sh
echo "Servindo em http://$IP_HOSPEDEIRO:8000/ferramenta.sh (Ctrl+C para encerrar)"
python3 -m http.server 8000 --bind "$IP_HOSPEDEIRO"
