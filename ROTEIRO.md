# Roteiro do experimento

Este arquivo reúne, na ordem, todos os comandos para preparar o ambiente, executar o cenário, coletar as evidências e analisar os resultados, com o que conferir em cada etapa. Ele, o `README.md`, os scripts e os arquivos de configuração bastam para reproduzir o experimento.

Convenções:

- Hospedeiro: Linux Mint. Todos os comandos do hospedeiro rodam na pasta onde este pacote foi extraído (ex.: `~/tcc-experimento`).
- Vítima: Debian 13 no VirtualBox, executada sem interface gráfica (*headless*). Toda interação é por SSH.
- Duas contas na vítima: `pesquisador` (administração, preparação e coleta) e `alvo` (somente o atacante simulado).
- IP fixo da vítima na rede host-only: `192.168.56.10`. IP do hospedeiro: `192.168.56.1`.
- Horários sempre em UTC.

## 0. Escolha do caminho

| Caminho | Para quê | O que usar |
|---|---|---|
| **A. Conferir os números publicados** | Verificar se os dados do repositório produzem as tabelas do trabalho | Seção 7.2 (sem VM) |
| **B. Reprodução fiel** | Repetir o cenário com as mesmas versões da execução original | VM pronta (`README.md`) + seções 1, 5, 6 e 7.1, com o Plaso 20261027 |
| **C. Nova execução** | Montar o ambiente do zero | Seções 1 a 8 |

Na nova execução (caminho C), os pacotes vêm dos repositórios atuais do Debian e do Osquery, e as versões podem ser diferentes das documentadas no `README.md`. Versões diferentes podem gerar registros diferentes; para comparar com o trabalho, registre as versões (`coleta/versoes.txt`) e prefira o caminho B.

## 1. Hospedeiro (uma vez)

```bash
grep -c -e vmx -e svm /proc/cpuinfo           # precisa ser maior que 0
sudo apt update
sudo apt install -y virtualbox openssh-client python3 netcat-openbsd curl docker.io
sudo usermod -aG docker $USER                  # depois saia da sessão e entre de novo
VBoxManage --version
chmod +x hospedeiro/*.sh
docker pull log2timeline/plaso:20261027        # versão usada no trabalho (ver hospedeiro/ambiente.conf)
ssh-keygen -t ed25519 -f chave_teste_tcc -N "" -C teste-tcc   # chave usada na ação B03
```

Conferir: `docker run --rm log2timeline/plaso:20261027 log2timeline --version` deve mostrar `20261027`. A chave pública `chave_teste_tcc.pub` fica na raiz do pacote, onde o `hospedeiro/registrar_acao.sh` a procura (variável `CHAVE_PUBLICA_ARQ` em `hospedeiro/ambiente.conf`).

## 2. VirtualBox

```bash
VBoxManage list hostonlyifs | grep -E "Name|IPAddress"   # deve existir vboxnet0 com 192.168.56.1
VBoxManage hostonlyif create                              # só se não existir
VBoxManage hostonlyif ipconfig vboxnet0 --ip 192.168.56.1 --netmask 255.255.255.0
```

Crie a VM `tcc-vitima` pela interface do VirtualBox: Debian 64-bit, 2 CPUs, 2048 MB, disco VDI de 20 GB, Adaptador 1 = NAT, Adaptador 2 = Placa de rede exclusiva de hospedeiro (`vboxnet0`). Desmarque a instalação desassistida.

Caminho B: em vez de criar a VM, importe `tcc-vitima-pre-cenario.ova` (Arquivo → Importar Appliance), associe o Adaptador 2 a `vboxnet0`, inicie a VM e siga para a seção 5. A VM já está no estado do *snapshot* `02-baseline`.

## 3. Debian (única vez em que se usa a janela da VM)

Na instalação: nome `vitima`; defina senha de root; primeiro usuário `pesquisador`; software apenas **servidor SSH** e **utilitários padrão do sistema**.

Após o primeiro boot, no console, como root:

```bash
apt install -y sudo systemd-timesyncd
usermod -aG sudo pesquisador
adduser alvo && usermod -aG sudo alvo
ip -br link                                   # anote o nome da 2ª interface (ex.: enp0s8)
cat >> /etc/network/interfaces <<'CFG'

allow-hotplug enp0s8
iface enp0s8 inet static
    address 192.168.56.10/24
CFG
ifup enp0s8 && ip -br addr
```

No hospedeiro:

```bash
ssh-copy-id pesquisador@192.168.56.10          # só para o pesquisador; o alvo entra com senha
ssh pesquisador@192.168.56.10 'id; timedatectl | grep synchronized'
ssh alvo@192.168.56.10 'id'
```

Conferir: `System clock synchronized: yes` e as duas contas no grupo `sudo`.

Desligue e preserve a imagem original (antes de qualquer snapshot):

```bash
ssh pesquisador@192.168.56.10 'sudo poweroff'
VBoxManage showvminfo tcc-vitima --machinereadable | grep -i '\.vdi'
VBoxManage clonemedium disk "<caminho do .vdi>" vitima_original.vdi
sha256sum vitima_original.vdi | tee vitima_original.vdi.sha256
VBoxManage startvm tcc-vitima --type headless
cd hospedeiro && ./snapshot_vm.sh 00-instalacao-limpa && cd ..
```

## 4. Preparação dos mecanismos (sessão do pesquisador)

```bash
scp -r vitima pesquisador@192.168.56.10:~/tcc-scripts
ssh pesquisador@192.168.56.10
sudo -i
mv /home/pesquisador/tcc-scripts /root/tcc-scripts && cd /root/tcc-scripts && chmod +x *.sh
./00_preparar.sh
```

O `00_preparar.sh` interrompe a execução com uma mensagem `ERRO` se uma etapa crítica falhar (instalação, rsyslog, regras do `auditd`, configuração do AIDE). Conferir: `/root/tcc/versoes.txt` com as versões e `/root/tcc/auditd_regras_carregadas.txt` com as regras do experimento.

Snapshot no hospedeiro: `./snapshot_vm.sh 01-ferramentas`.

Os próximos scripts são longos; rode-os dentro do `tmux` (instalado pelo `00_preparar.sh`) para não perder a execução se o SSH cair:

```bash
tmux new -s tcc          # para sair sem interromper: Ctrl+B e depois D; para voltar: tmux attach -t tcc
cd /root/tcc-scripts
./01_medir_overhead.sh 5000 5
./02_medir_ruido.sh 60
./03_baseline.sh
```

Conferir: `auditctl -s` deve mostrar `enabled 2` (regras travadas) ao fim do `03_baseline.sh`.

Snapshot no hospedeiro: `./snapshot_vm.sh 02-baseline`.

## 5. Cenário

Terminais no hospedeiro:

| Terminal | Uso |
|---|---|
| A | `ssh alvo@192.168.56.10` (só comandos do plano) |
| B | `cd hospedeiro && ./registrar_acao.sh <ID>` antes de cada ação |
| C | `cd hospedeiro && ./servir_ferramenta.sh` (deixar rodando) |
| D | `cd hospedeiro`: snapshots e `./receber_exfiltracao.sh` |
| E | sessão do pesquisador (`sudo -i`), parada, usada só no X01 |

Ciclo de cada ação: registrar no B, digitar no A o comando mostrado, esperar terminar, aguardar cerca de 10 segundos.

Na ação B03, o `registrar_acao.sh` substitui `CHAVE_PUBLICA_TESTE` pela chave de `chave_teste_tcc.pub` e confere se ela é uma chave pública SSH válida antes de registrar o horário.

Serviços de apoio, que escutam apenas no endereço do hospedeiro na rede host-only:

| Script | Porta | Finalidade |
|---|---|---|
| `servir_ferramenta.sh` | 8000/TCP (HTTP) | Entrega a ferramenta simulada da ação C02 |
| `receber_exfiltracao.sh` | 9001/TCP | Recebe o arquivo enviado na ação E04 |

As fases não recebem snapshot próprio (a separação é feita pelos horários do gabarito). Antes do E04: `./receber_exfiltracao.sh` no D. No X01: registrar no B e rodar **no E** `/root/tcc-scripts/snapshot_osquery.sh durante`. Após o F05: rode `sync` no E e então `./snapshot_vm.sh final` no D.

## 6. Coleta

No terminal E (pesquisador, root):

```bash
cd /root/tcc-scripts && ./04_coletar.sh
```

O `04_coletar.sh` continua coletando mesmo se uma etapa falhar, para não perder as demais evidências, e termina com código 2 e a mensagem `Coleta concluida COM n ERRO(S)` nesse caso. O AIDE retorna códigos de 1 a 7 quando encontra alterações, o que é esperado; só códigos a partir de 14 são tratados como erro.

No hospedeiro:

```bash
scp pesquisador@192.168.56.10:coleta_vitima.tar.gz .
sha256sum coleta_vitima.tar.gz && tar xzf coleta_vitima.tar.gz
cat coleta/contas.txt        # anote uid_pesquisador
```

Conferir: o resumo SHA-256 deve ser igual ao gravado na vítima em `/root/tcc/coleta_vitima.tar.gz.sha256`, e `cd coleta && sha256sum -c hashes.sha256` não deve apontar divergências.

## 7. Análise

### 7.1 Nova execução

Substitua `UID_P` pelo `uid_pesquisador` de `coleta/contas.txt`.

```bash
python3 analise/montar_gabarito.py hospedeiro/plano_acoes.tsv hospedeiro/execucao.csv gabarito.csv
python3 analise/normalizar_auditd.py coleta/logs/audit/audit.log audit_eventos.csv
python3 analise/diff_osquery.py coleta/osquery osquery_diff.csv
python3 analise/volume_por_fase.py gabarito.csv coleta/logs/audit/audit.log coleta/logs/auth.log coleta/logs/syslog \
    volume_por_fase.csv --excluir-auid UID_P --excluir-usuario pesquisador
```

A opção `--excluir-janela INICIO FIM` (UTC, ISO) serve apenas para corrigir um problema operacional, como um comando de coleta digitado por engano na sessão do `alvo`. Ela não faz parte de uma execução normal; se for usada, registre o motivo no caderno de campo.

Plaso (VM desligada, no estado do snapshot `final`):

```bash
VBoxManage controlvm tcc-vitima acpipowerbutton      # aguarde desligar
VBoxManage snapshot tcc-vitima restore final
VBoxManage showvminfo tcc-vitima --machinereadable | grep -i '\.vdi'
VBoxManage clonemedium disk "<disco atual>.vdi" vitima_final.raw --format RAW
cd hospedeiro && ./timeline_plaso.sh ../vitima_final.raw && cd ..
python3 analise/mesclar_timeline.py gabarito.csv super_timeline.csv \
    --plaso hospedeiro/plaso/timeline_plaso.csv --extra audit_eventos.csv osquery_diff.csv \
    --excluir-auid UID_P --excluir-usuario pesquisador
```

O `timeline_plaso.sh` usa a imagem definida em `PLASO_IMAGEM` (`hospedeiro/ambiente.conf`) e grava em `hospedeiro/plaso/imagem_docker.txt` o *digest* da imagem efetivamente usada. Para fixar a imagem exata, troque o valor de `PLASO_IMAGEM` por `log2timeline/plaso@sha256:<digest>`.

Na `super_timeline.csv`, a coluna `acao_gabarito` indica apenas a ação em curso no instante de cada evento (associação temporal). Ela não prova que o evento foi causado pela ação. As evidências validadas por atributos do evento (auid, programa, comando, arquivo e resultado da operação) são as registradas na matriz de cobertura (seção 7.3).

### 7.2 Reprodução dos números publicados (execução original)

Na execução original, a captura intermediária do Osquery (X01) foi digitada por engano na sessão do `alvo`, e seus eventos ficaram com o auid da conta do atacante simulado. Por isso, os registros do `auditd`, do `rsyslog` e do Plaso entre 04:35:00 e 04:40:30 UTC foram desconsiderados; a captura do Osquery foi mantida. O uid do pesquisador era 1000. Com o pacote `coleta_vitima.tar.gz` da *release* v1.0 extraído na raiz (pasta `coleta/`):

```bash
python3 analise/montar_gabarito.py hospedeiro/plano_acoes.tsv dados/execucao.csv gabarito.csv
python3 analise/normalizar_auditd.py coleta/logs/audit/audit.log audit_eventos.csv
python3 analise/diff_osquery.py coleta/osquery osquery_diff.csv
python3 analise/volume_por_fase.py gabarito.csv coleta/logs/audit/audit.log coleta/logs/auth.log coleta/logs/syslog \
    volume_por_fase.csv --excluir-auid 1000 --excluir-usuario pesquisador \
    --excluir-janela 2026-11-12T04:35:00Z 2026-11-12T04:40:30Z
```

Para a *super timeline*, a mesma janela foi aplicada ao `mesclar_timeline.py`:

```bash
python3 analise/mesclar_timeline.py gabarito.csv super_timeline.csv \
    --plaso hospedeiro/plaso/timeline_plaso.csv --extra audit_eventos.csv osquery_diff.csv \
    --excluir-auid 1000 --excluir-usuario pesquisador \
    --excluir-janela 2026-11-12T04:35:00Z 2026-11-12T04:40:30Z
```

A timeline do Plaso depende da imagem do disco final da vítima, que não é distribuída; o resultado consolidado está em `dados/super_timeline.csv`.

O teste que mostrou que o Plaso 20261027 não gera eventos a partir do `audit.log` no formato `ENRICHED` (Seção 4.6 do trabalho) pode ser repetido com:

```bash
cd hospedeiro && ./teste_plaso_0x1d.sh ../coleta/logs/audit/audit.log && cd ..
```

O resultado esperado é 0 eventos para o arquivo original e 199.229 eventos para a cópia sem o caractere 0x1d.

### 7.3 Cobertura e conjunto mínimo de fontes

A matriz `resultados/cobertura.csv` registra, para cada uma das 34 ações, a classificação de cada fonte (`Sim`, `Parcial` ou `Nao`) e a evidência observada. Uma detecção é completa quando o registro identifica a ação, o objeto (quando houver) e o momento com precisão de segundos; a cobertura ponderada atribui 1 a `Sim`, 0,5 a `Parcial` e 0 a `Nao`.

```bash
python3 analise/conjunto_minimo.py resultados/cobertura.csv resultados/conjunto_minimo.csv
```

- Entrada: `resultados/cobertura.csv`.
- Saída: `resultados/conjunto_minimo.csv`, com a cobertura de todas as 63 combinações de fontes, e um resumo na tela com a melhor combinação para cada número de fontes, o conjunto mínimo e a cobertura isolada de cada fonte.
- Resultado esperado: conjunto mínimo `auditd` (97,1%); sem o `auditd`, `journald+aide+osquery` (51,5%). Esses valores correspondem às Tabelas 14 e 15 do trabalho.

### 7.4 Conferência automática

```bash
python3 analise/validar_resultados.py
```

O script lê os CSVs de `dados/` e `resultados/`, recalcula as coberturas, as combinações, o volume por fase e a contagem da *super timeline*, e compara com os valores publicados no trabalho. Termina com `Todos os valores conferem com a monografia.` ou lista as divergências.

## 8. Empacotamento dos resultados

```bash
bash analise/montar_envio.sh
```

Gera `envio_tcc.zip` com o caderno de campo, o gabarito, os resultados da análise e os extratos da coleta, sem imagens de disco, sem os registros brutos completos e sem a chave privada `chave_teste_tcc`, que não deve ser compartilhada.
