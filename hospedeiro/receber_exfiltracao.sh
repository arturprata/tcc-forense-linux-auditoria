#!/usr/bin/env bash
# Recebe o arquivo enviado na acao E04. Deixe rodando antes de executar E04.
# O receptor escuta apenas no endereco do hospedeiro na rede host-only (porta 9001).
set -uo pipefail
source "$(cd "$(dirname "$0")" && pwd)/ambiente.conf"
echo "Aguardando conexao em $IP_HOSPEDEIRO:9001..."
if nc -h 2>&1 | grep -q -- "-N"; then nc -l "$IP_HOSPEDEIRO" 9001 > recebido.tar.gz         # netcat OpenBSD
else nc -l -s "$IP_HOSPEDEIRO" -p 9001 > recebido.tar.gz; fi                               # netcat tradicional
[ -s recebido.tar.gz ] || { echo "ERRO: nenhum dado recebido"; exit 1; }
ls -l recebido.tar.gz && sha256sum recebido.tar.gz
