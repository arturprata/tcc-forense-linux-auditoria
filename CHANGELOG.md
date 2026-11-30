# Histórico de versões

## v1.1

Correções de resultados derivados e melhorias de reprodutibilidade. Os dados experimentais (`dados/`) não foram alterados.

### Resultados

- `resultados/cobertura.csv`: a ação C01 (criação do diretório oculto `~/.cache/.ferramentas`) passou de `Parcial` para `Nao` na coluna do Osquery. A única evidência do Osquery era o diretório `~/.cache`, criado antes, na ação B04, que não demonstra a criação de `.ferramentas`. Com isso, o Osquery passa a ter 1 detecção completa, 10 parciais e 23 ausentes (cobertura ponderada de 17,6%; algum registro em 32,4% das ações), como na versão final do trabalho.
- `resultados/conjunto_minimo.csv`: recalculado a partir da matriz corrigida. O conjunto mínimo continua sendo o `auditd` (97,1%), e a melhor combinação sem o `auditd` continua sendo *journal*, AIDE e Osquery (51,5%).

### Scripts

- `analise/validar_resultados.py` (novo): recalcula as coberturas, as combinações de fontes, o volume por fase e a contagem da *super timeline* a partir dos CSVs publicados e compara com os valores do trabalho.
- `hospedeiro/teste_plaso_0x1d.sh` (novo): repete o teste que mostrou que o Plaso 20261027 não gera eventos a partir do `audit.log` no formato `ENRICHED`.
- `hospedeiro/timeline_plaso.sh`: usa a imagem do Plaso definida em `PLASO_IMAGEM` (`hospedeiro/ambiente.conf`), fixada em `log2timeline/plaso:20261027`, e registra o *digest* da imagem usada.
- `hospedeiro/registrar_acao.sh`: substitui `CHAVE_PUBLICA_TESTE` na ação B03 pela chave pública indicada em `CHAVE_PUBLICA_ARQ` e confere o formato da chave antes de registrar o horário.
- `hospedeiro/servir_ferramenta.sh` e `hospedeiro/receber_exfiltracao.sh`: escutam apenas no endereço do hospedeiro na rede *host-only*.
- `vitima/comum.sh`, `vitima/00_preparar.sh` e `vitima/04_coletar.sh`: verificação explícita das etapas críticas. A preparação é interrompida quando não é seguro continuar; a coleta prossegue para não perder evidências, registra cada falha e termina com código 2 se houver erro. Os códigos de saída de 1 a 7 do AIDE, que indicam alterações encontradas, continuam tratados como esperados.
- `analise/mesclar_timeline.py`: documentação de que a coluna `acao_gabarito` é uma associação temporal.

### Documentação

- `ROTEIRO.md`: passa a ser autossuficiente; separa a conferência dos números publicados, a reprodução fiel e a nova execução; traz os comandos exatos da execução original, incluindo a janela excluída por causa do X01, e o cálculo do conjunto mínimo.
- `README.md`: caminhos de reprodução, verificação da VM pronta em Linux, Windows e macOS, avisos de segurança e portas dos serviços de apoio.

## v1.0

Scripts, configurações, dados e resultados da execução de 12/11/2026, na forma usada no experimento.
