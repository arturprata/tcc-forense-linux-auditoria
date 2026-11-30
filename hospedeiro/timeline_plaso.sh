#!/usr/bin/env bash
# Gera a timeline com Plaso (via Docker) a partir da imagem RAW do snapshot final.
# Uso: ./timeline_plaso.sh /caminho/vitima_final.raw
# A imagem Docker e definida em ambiente.conf (PLASO_IMAGEM); a execucao original usou a 20261027.
set -euo pipefail
IMG=$(realpath "${1:?informe a imagem .raw}")
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/ambiente.conf"
SAIDA="$DIR/plaso"; mkdir -p "$SAIDA"
cp "$DIR/filtro_plaso.yaml" "$SAIDA/"
cd "$SAIDA"
docker pull "$PLASO_IMAGEM"
docker image inspect --format '{{index .RepoDigests 0}}' "$PLASO_IMAGEM" | tee imagem_docker.txt
docker run --rm "$PLASO_IMAGEM" log2timeline --version | tee versao_plaso.txt
sha256sum "$IMG" | tee imagem.sha256
TIMEFORMAT=%R
{ time docker run --rm -v "$SAIDA":/data -v "$(dirname "$IMG")":/img:ro "$PLASO_IMAGEM" \
    log2timeline --storage-file /data/timeline.plaso --parsers linux \
    --partitions all --volumes all --unattended \
    --file-filter /data/filtro_plaso.yaml "/img/$(basename "$IMG")"; } 2> tempo_log2timeline.txt
docker run --rm -v "$SAIDA":/data "$PLASO_IMAGEM" pinfo /data/timeline.plaso > pinfo.txt
docker run --rm -v "$SAIDA":/data "$PLASO_IMAGEM" \
    psort -o l2tcsv --output_time_zone UTC -w /data/timeline_plaso.csv /data/timeline.plaso
[ -s timeline_plaso.csv ] || { echo "ERRO: timeline_plaso.csv nao foi gerado"; exit 1; }
echo "Gerado: $SAIDA/timeline_plaso.csv (veja pinfo.txt para os parsers usados)"
