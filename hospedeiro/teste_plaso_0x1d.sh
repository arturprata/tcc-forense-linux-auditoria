#!/usr/bin/env bash
# Reproduz o teste da Secao 4.6 do trabalho: o interpretador text/selinux do Plaso nao gera
# eventos do audit.log no formato ENRICHED, que contem o caractere de controle 0x1d.
# Compara o arquivo original com uma copia em que o 0x1d foi trocado por espaco.
# Uso: ./teste_plaso_0x1d.sh /caminho/audit.log   (por exemplo, coleta/logs/audit/audit.log)
set -euo pipefail
ORIG=$(realpath "${1:?informe o audit.log}")
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/ambiente.conf"
T="$DIR/teste_0x1d"; rm -rf "$T"; mkdir -p "$T"
cp "$ORIG" "$T/audit.log"
tr '\035' ' ' < "$ORIG" > "$T/audit_sem_1d.log"
echo "Linhas do arquivo: $(wc -l < "$T/audit.log"); linhas com 0x1d: $(grep -c $'\x1d' "$T/audit.log" || true)"
for f in audit audit_sem_1d; do
  docker run --rm -v "$T":/data "$PLASO_IMAGEM" log2timeline --storage-file "/data/$f.plaso" \
      --parsers text/selinux --unattended "/data/$f.log" > "$T/$f.log2timeline.txt" 2>&1
  docker run --rm -v "$T":/data "$PLASO_IMAGEM" psort -o dynamic -w "/data/$f.csv" "/data/$f.plaso" \
      > "$T/$f.psort.txt" 2>&1
  n=$(( $(wc -l < "$T/$f.csv") - 1 )); [ "$n" -lt 0 ] && n=0
  echo "$f.log: $n eventos"
done
echo "Resultado da execucao original (Plaso 20261027): audit.log 0 eventos; audit_sem_1d.log 199.229 eventos."
