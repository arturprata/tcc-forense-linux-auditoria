#!/usr/bin/env python3
"""Confere se os arquivos publicados reproduzem os principais numeros da monografia.

Le os CSVs de dados/ e resultados/, recalcula as metricas e compara com os valores
publicados no trabalho (Tabelas 10, 14 e 15 e Secao 4.6). Termina com codigo 0 se
tudo confere e com codigo 1 se houver alguma divergencia.

Uso (na raiz do repositorio): python3 analise/validar_resultados.py
"""
import csv, itertools, sys, unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
VALOR = {"sim": 1.0, "parcial": 0.5, "nao": 0.0, "": 0.0}

# Valores publicados na monografia
ESPERADO = {
    "acoes": 34,
    "cobertura_ponderada": {"auditd": 97.1, "rsyslog": 22.1, "journald": 35.3, "aide": 23.5,
                            "osquery": 17.6, "bash_history": 2.9},
    "algum_registro": {"auditd": 100.0, "rsyslog": 29.4, "journald": 35.3, "aide": 41.2,
                       "osquery": 32.4, "bash_history": 5.9},
    "osquery_sim_parcial_nao": (1, 10, 23),
    "melhor_sem_auditd": ("journald+aide+osquery", 51.5, 64.7),
    "conjunto_minimo": "auditd",
    "auditd_eventos_cenario": 1624,
    "auditd_bytes_cenario": 1499291,
    "authlog_linhas_cenario": 31,
    "syslog_linhas_cenario": 70,
    "super_timeline": {"total": 2221, "auditd": 1659, "plaso": 522, "osquery": 40},
}

falhas = []
def confere(nome, obtido, esperado):
    ok = obtido == esperado
    print(f"[{'OK ' if ok else 'ERRO'}] {nome}: obtido {obtido}, esperado {esperado}")
    if not ok:
        falhas.append(nome)

def norm(s):
    return unicodedata.normalize("NFKD", s.strip().lower()).encode("ascii", "ignore").decode()

def ler(caminho):
    with open(RAIZ / caminho, encoding="utf-8") as f:
        return list(csv.DictReader(f))

# 1. Gabarito (a linha X01 e a captura intermediaria do Osquery, nao uma acao do invasor)
gabarito = [r for r in ler("dados/gabarito.csv") if not r["id"].startswith("X")]
confere("acoes simuladas no gabarito (sem a X01)", len(gabarito), ESPERADO["acoes"])

# 2. Matriz de cobertura
cob = ler("resultados/cobertura.csv")
confere("acoes na matriz de cobertura", len(cob), ESPERADO["acoes"])
confere("mesmas acoes no gabarito e na matriz",
        [r["id"] for r in cob], [r["id"] for r in gabarito])
fontes = [c for c in cob[0] if c not in ("id", "acao", "evidencia_observada")]
mat = {f: [VALOR[norm(r[f])] for r in cob] for f in fontes}
n = len(cob)
for f in fontes:
    confere(f"cobertura ponderada {f} (%)", round(100 * sum(mat[f]) / n, 1),
            ESPERADO["cobertura_ponderada"][f])
    confere(f"acoes com algum registro {f} (%)", round(100 * sum(v > 0 for v in mat[f]) / n, 1),
            ESPERADO["algum_registro"][f])
o = mat["osquery"]
confere("Osquery: Sim, Parcial, Nao", (o.count(1.0), o.count(0.5), o.count(0.0)),
        ESPERADO["osquery_sim_parcial_nao"])

# 3. Combinacoes de fontes
def avalia(comb):
    melhor = [max(mat[f][i] for f in comb) for i in range(n)]
    return sum(melhor), sum(v > 0 for v in melhor)

sem_auditd = [f for f in fontes if f != "auditd"]
melhores = []
for k in range(1, len(sem_auditd) + 1):
    for comb in itertools.combinations(sem_auditd, k):
        p, a = avalia(comb)
        melhores.append((p, -k, comb, a))
p, _, comb, a = max(melhores)
nome, pct, algum = ESPERADO["melhor_sem_auditd"]
confere("menor combinacao de cobertura maxima sem auditd", "+".join(comb), nome)
confere("cobertura dessa combinacao (%)", round(100 * p / n, 1), pct)
confere("acoes com algum registro nessa combinacao (%)", round(100 * a / n, 1), algum)

todas = []
for k in range(1, len(fontes) + 1):
    for c in itertools.combinations(fontes, k):
        todas.append((avalia(c)[0], k, "+".join(c)))
maximo = max(t[0] for t in todas)
minimo = min((t for t in todas if t[0] == maximo), key=lambda t: t[1])
confere("conjunto minimo com cobertura maxima", minimo[2], ESPERADO["conjunto_minimo"])

# 4. conjunto_minimo.csv deve estar coerente com cobertura.csv
publicado = {r["combinacao"]: float(r["cobertura_percentual"]) for r in ler("resultados/conjunto_minimo.csv")}
recalc = {t[2]: round(100 * t[0] / n, 1) for t in todas}
diverg = sorted(c for c in recalc if publicado.get(c) != recalc[c])
confere("combinacoes de conjunto_minimo.csv divergentes da matriz", diverg, [])

# 5. Volume por fase (Tabela 10)
vol = ler("dados/volume_por_fase.csv")
soma = lambda fonte, campo: sum(int(r[campo]) for r in vol if r["fonte"] == fonte)
confere("eventos do auditd no cenario", soma("auditd", "eventos_ou_linhas"), ESPERADO["auditd_eventos_cenario"])
confere("bytes do auditd no cenario", soma("auditd", "bytes"), ESPERADO["auditd_bytes_cenario"])
confere("linhas do auth.log no cenario", soma("auth.log", "eventos_ou_linhas"), ESPERADO["authlog_linhas_cenario"])
confere("linhas do syslog no cenario", soma("syslog", "eventos_ou_linhas"), ESPERADO["syslog_linhas_cenario"])

# 6. Super timeline (Secao 4.6)
st = ler("dados/super_timeline.csv")
contar = lambda prefixo: sum(1 for r in st if r["fonte"].startswith(prefixo))
esp = ESPERADO["super_timeline"]
confere("eventos na super timeline", len(st), esp["total"])
confere("eventos do auditd na super timeline", contar("auditd"), esp["auditd"])
confere("eventos do Plaso na super timeline", contar("plaso"), esp["plaso"])
confere("eventos do Osquery na super timeline", contar("osquery"), esp["osquery"])

print()
if falhas:
    print(f"{len(falhas)} divergencia(s): " + "; ".join(falhas))
    sys.exit(1)
print("Todos os valores conferem com a monografia.")
