# Estágios em detalhe

No **modo alteração**, siga também `references/alteracao.md` (ponto de
partida, documentação do sistema e as regras de cada estágio marcadas abaixo).

## 1. grill-me (sessão principal)

Entreviste o usuário sobre o projeto. Uma pergunta por vez, no máximo 8.
Cubra: usuários e papéis, fluxos principais, stack (se ele já tiver preferência),
restrições (offline, pagamentos, LGPD/RGPD, países), integrações, prazo e o que
fica fora do MVP. Não pergunte o que já está na descrição nem, no modo
alteração, o que "Visão" e "Estrutura" do `mapa-codigo.md` já respondem.

**Contexto antes de perguntar.** Leia o `CLAUDE.md` ou `AGENTS.md` da raiz do
projeto (e, no modo alteração, o das pastas que a mudança deve tocar), as 3
entradas do topo de `historico.md` e "Convenções" do `mapa-codigo.md`, se
existirem. Decisão que um deles já toma não vira pergunta aberta: vira
**confirmação**, com a fonte ("Arredondamento por item, como decidido na
fase2 (`historico.md`). Continua valendo?"). Junte até 4 confirmações numa
pergunta só; ela conta 1 no limite de 8. Fato que está no código (o mapa
aponta onde) você busca, não pergunta.

Salve em `.project/qa.json`:
```json
{ "descricao": "...", "respostas": [{"pergunta": "...", "resposta": "...",
  "fonte": "perguntada"}],
  "stack": {}, "fora_do_mvp": [] }
```

`fonte` é `perguntada`, `confirmada: <arquivo ou fase>` (o usuário confirmou
o que o contexto dizia) ou `mudou: <decisão antiga e onde>` (o usuário
trocou; a spec diz o que muda, como em `historico.md`). Uma resposta de uma
confirmação agrupada vira um item por decisão.

## 2. to-spec → scaffold-architect (pausa)

Peça ao architect para gerar `.project/spec.md` a partir de `qa.json`, com:
visão geral, arquitetura, modelos de dados, endpoints/contratos, fluxos de
usuário, requisitos não funcionais, fora do escopo, e a seção
**"Segurança e dados pessoais"** descrita em `references/security.md` (parte A).

**Modo alteração com documentação do sistema:** a spec ganha a seção
"Documentação afetada" (ver `alteracao.md`).

**Modo alteração:** passe ao architect o caminho do `mapa-codigo.md`; ele
parte do mapa e lê no código só as áreas que a alteração toca. Com
`historico.md`, passe também o caminho: se a alteração muda uma decisão de
rodada anterior, a spec diz qual, de que fase e por que muda
(`references/historico.md`).

**Premissas sobre terceiros:** quando a spec depende de como um serviço de
fora se comporta (API de pagamento, emissor de nota ou fatura, consulta
pública, regra de órgão ou do contador), ela ganha a seção "Premissas sobre
terceiros", uma linha por premissa: id (`P-01`), o que se supõe, como
confirmar (`conta de teste`, `suporte` ou `pessoa`) e o que muda se for
falsa. Sem nenhuma, a seção diz "nenhuma".

**Tamanho:** a spec tem no máximo ~30 mil caracteres. Ela descreve decisões,
contratos e regras; detalhe de implementação fica nos tickets. Spec maior é
lida inteira por vários agentes e multiplica o custo.

Depois: mostre um resumo de 10 linhas, peça ao usuário para revisar o arquivo e
**espere a aprovação explícita** antes de continuar. Se ele pedir mudanças,
reenvie ao architect com as mudanças.

## 3. risks-tech-debt → scaffold-architect

Gere `.project/risks.yaml`:
```yaml
risks:
  - id: RISK-001
    titulo: ...
    severidade: alta|media|baixa
    mitigacao: ...
    quando: mvp|v2
tech_debt:
  - id: TD-001
    titulo: ...
    motivo: ...
    origem: risco          # risco | SECURITY-00X | code-review
    preexistente: false    # modo alteração: código que a alteração não tocou
```
Riscos de severidade alta com `quando: mvp` viram requisitos na etapa 5.

Inclua também a lista `security_requirements` (formato em
`references/security.md`, parte A). Cada requisito precisa ser testável.

### Sondagem das premissas (fim do estágio 3)

Premissa sobre terceiros que só se confirma depois da implementação vira
retrabalho depois do gate: numa execução real, os testes passaram contra um
simulador escrito com as premissas, e a conta de teste mostrou, no mesmo dia,
que o serviço recusaria a operação principal. Por isso, se a spec tem premissas com
`conta de teste`, pergunte antes do estágio 4:
> A spec tem N premissas que a conta de teste de <serviço> responde (P-01,
> ...). Há conta de teste ou sandbox com credencial configurada? Sondo agora,
> só com operações de teste que desfaço no fim?

Com o sim, lance o `scaffold-tester` (medio) com a lista das premissas e
estas regras:

- só conta de teste, sandbox ou modo de teste, nunca produção; se a
  configuração apontar para produção ou não der para saber, ele para e diz;
- a credencial vem da variável de ambiente ou do cofre que o usuário indicar,
  nunca do prompt, do chat, da pasta de documentos ou do log;
- chamadas mínimas e reversíveis (rascunho, modo de teste); o que ele criou,
  ele apaga no fim;
- grava `.project/sondagens.md`, por premissa: data, requisição (sem segredo
  nem dado pessoal), o trecho da resposta que decide (status, campos,
  mensagem de erro) e o veredito `confirmada`, `negada` ou `inconclusiva`.

Premissa negada muda a spec: mande o architect ajustar a spec e os riscos,
mostre ao usuário o que mudou e espere a aprovação, como no estágio 2. Sem
conta de teste, ou premissa de `suporte` ou `pessoa`: ela fica aberta e segue
para os estágios 5, 8 e 11.

## 4. to-design → scaffold-designer

Gere em `.project/design/`: `design-system.md` (cores, tipografia, espaçamento),
`screens.md` (wireframes em texto de cada tela), `user-flows.md`,
`components.md`. Sem Figma: tudo em Markdown.

## 5. to-tickets → scaffold-planner

Gere dois tipos de arquivo:

- `.project/tickets.yaml`: o **índice**, só com os campos abaixo (sem descrição
  longa). É o que o router e o orquestrador leem.
- `.project/tickets/<id>.md`: **um arquivo por ticket**, autossuficiente, com a
  descrição, os critérios, os testes e os **trechos da spec, do design e dos
  riscos que o ticket usa** (copiados, não referenciados; o `ondas.py` do
  estágio 6 avisa quando um id de regra citado não traz a frase). Do pipeline, o
  implementador lê só este arquivo e o `regras-implementacao.md` (estágio 7).
  Máximo de ~4 mil caracteres por ticket.

Convenções que valem para todos os tickets (nomes, estrutura, padrão de
testes) ficam no topo do índice, em `convencoes:`, curtas; no estágio 7 elas
vão para a seção "Todos" de `regras-implementacao.md`.

**Tamanho do ciclo:** se passar de ~30 tickets, pare e proponha ao usuário
dividir em ciclos menores (cada um com seus estágios 5 a 11). Ciclo grande faz
o contexto do orquestrador crescer sem parar.

**Mais de ~10 tickets previstos:** divida em lotes (por área ou módulo) e lance
um `scaffold-planner` por lote, um depois do outro. Cada um recebe o escopo do
lote e os ids já usados, lê o índice gravado e acrescenta os seus tickets. Quem
depende do ciclo inteiro (ticket dono de arquivo de registro) fica no último
lote. Em execuções reais, um planner só para o ciclo todo parou no limite de
turnos com tickets medidos e não gravados.

Topo do índice e cada ticket:
```yaml
convencoes:                         # até ~10 linhas, valem para todos os tickets
  - ...
tickets:
- id: BE-001
  titulo: ...
  area: backend|frontend|infra
  depende_de: []
  arquivos: [backend/app/auth.py]   # diretórios/arquivos que o ticket toca
  docs: [README.md]                 # modo alteração: documentos do sistema que o ticket atualiza
  security_reqs: [SR-001]           # requisitos de segurança que o ticket cumpre
  criterios_aceite: [...]
  testes: [...]
  testes_alterados: []              # modo alteração: teste da base que o ticket muda, com o motivo
  muda: [Pedido.Total, "Titulo_Antigo: sai"]  # modo alteração: nomes que o ticket remove, renomeia ou altera
```
**Dependências:** `B` depende de `A` só se `B` usa algo que `A` cria (arquivo,
tipo, endpoint, migração, registro de injeção de dependência); o arquivo de
`B` diz o quê, numa linha por dependência (`A: cria src/x/servico.py`). Ordem
de leitura ou "faz sentido vir depois" não é dependência: numa execução real,
uma cadeia assim pôs dezenas de tickets em ondas de um só, em série. Quem
registra cada peça (injeção de dependência, rotas, menu) é dito no ticket que
a cria ou num ticket dono que depende de todos.

**Tamanho pelo código, não pela descrição:** no modo alteração, antes de
fechar um ticket que muda arquivo existente, meça com busca: linhas do arquivo,
chamadores e testes dos símbolos que ele muda. Chamadores e testes que mudam
entram em `arquivos`. Passou de ~1.500 linhas mexidas num arquivo, ~5
arquivos ou ~40 pontos de chamada, divida já no plano e diga no arquivo do
ticket onde está o molde a seguir (`arquivo:linha`). Numa execução real, os
tickets que não foram medidos viraram três a oito partes no estágio 7, cada
uma relendo o mesmo arquivo grande.

Tickets pequenos (meio dia de trabalho humano no máximo). Inclua os riscos altos
do MVP como tickets ou critérios de aceite. Cada item de `security_requirements`
deve aparecer como critério de aceite (com teste) em pelo menos um ticket, que
o lista em `security_reqs`.

**Simuladores de serviço externo** (fake, mock, stub, simulador de
desenvolvimento): reproduzem as respostas gravadas em `sondagens.md`,
inclusive os erros, e o ticket copia o trecho da sondagem que usa. O que
depende de premissa aberta fica atrás de configuração, e o ticket diz qual
premissa supõe.

**Arquivos de registro:** arquivo que precisa de uma entrada para cada valor
novo (rótulo ou tradução de enum, ação ou chave de auditoria, categoria de
filtro, mapa de nomes, lista fixada por teste de contrato). Se vários tickets
criam valores para ele e um só é o dono (para não ser editado em paralelo), o
dono depende de todos os que criam valores e tem o critério "todo valor novo
da rodada tem entrada". Numa execução real, o dono rodou numa onda anterior e
as chaves criadas depois chegaram cruas à tela. No modo alteração, procure
esses arquivos em "Arquivos de registro" do `mapa-codigo.md` e confirme no
código.

**Mapa do código** (se existir): o planner preenche `arquivos` a partir dele
e copia em cada ticket o trecho do mapa que o ticket usa, como faz com a spec.

**Ticket de bootstrap obrigatório** (com `--pequeno`, só se a mudança mexer em
dependência ou ferramenta; ver `alteracao.md`): o primeiro ticket é sempre `INFRA-000`, sem
dependências, e todos os outros dependem dele. Ele cria a estrutura de pastas,
o runner de testes unitários (com um teste trivial passando), o linter, o
`.gitignore`, o `.env.example` e **todas as dependências previstas pela spec**.

**Manifestos de dependência** (`package.json`, lockfiles, `requirements.txt`,
`pyproject.toml`, `*.csproj`, `go.mod`...) só aparecem em `arquivos` do
`INFRA-000` ou de tickets de infra dedicados. Ticket comum não os lista; se o
implementador precisar de um pacote novo, ele pede ao orquestrador, que o
adiciona entre ondas.

## 6. assign-to-agents → scaffold-router (leve)

Dois passos: o router classifica, um script monta as ondas. O router não monta
ondas porque, numa execução real, ondas feitas por ele vieram com dependências
fora de ordem, arquivos repetidos na mesma onda e tickets inventados.

**1. Classificação.** O router lê só o índice `tickets.yaml` e as regras de
`references/model-routing.md` (coladas no prompt; com extensão que traz
roteamento calibrado, cole também a tabela dela, conforme
`references/extensoes.md`) e grava `.project/classificacao.json`:
```json
[{"id": "BE-001", "area": "backend", "complexity": "alta",
  "model": "forte", "motivo": "auth"}]
```

**2. Ondas.** Rode `scripts/ondas.py` (na pasta desta skill, ao lado de
`references/`) com a pasta de documentos. Use o primeiro que funcionar:

    python3 <skill>/scripts/ondas.py <documentos>
    python <skill>/scripts/ondas.py <documentos>
    py -3 <skill>/scripts/ondas.py <documentos>
    docker run --rm -v "<documentos>:/docs" -v "<skill>/scripts:/s:ro" python:3.12-slim python /s/ondas.py /docs

O script confere o índice (id duplicado, dependência que não existe, ciclo),
os requisitos de segurança do `risks.yaml` (requisito que nenhum ticket lista
em `security_reqs`, ticket que lista requisito que não existe) e a
classificação (ticket faltando, inventado ou repetido, nível inválido, forte
sem motivo) e só então grava `.project/agent-map.json`:
```json
{ "fonte": "scripts/ondas.py", "ondas": [
    { "onda": 1, "suite": "area", "tickets": [
      {"id": "INFRA-000", "area": "infra", "complexity": "baixa",
       "model": "leve", "motivo": ""} ] } ] }
```
`INFRA-000` fica sozinho na onda 1; cada ticket entra na primeira onda depois
das dependências em que nenhum outro toca os mesmos arquivos (um diretório
conflita com o que está dentro dele). Cada onda leva `suite`: `completa` a
cada 5 ondas e na última, `area` nas outras (verificação de fim de onda,
estágio 7). A saída é um resumo curto: use-o no plano, sem abrir o
`agent-map.json`. As linhas `aviso:` (como regra citada sem a frase) vão ao
usuário com o plano.

Com erro, o script não grava nada e sai com código 1. Erro de classificação:
reenvie ao router com as linhas de erro. Erro do índice (dependência que não
existe, ciclo, id duplicado, requisito de segurança sem ticket): é do
estágio 5; mande o planner corrigir o
`tickets.yaml` e rode o 6 de novo. Não edite o `agent-map.json` à mão; para
mudar um nível, mude a `classificacao.json` e rode o script de novo.

**Sem Python nem Docker:** monte as ondas você mesmo pela regra acima, grave
`"fonte": "orquestrador"` no `agent-map.json` e confira, ticket a ticket,
antes do plano:
- todo id do `tickets.yaml` aparece uma vez, e nenhum id fora dele;
- todo item de `security_requirements` do `risks.yaml` está em
  `security_reqs` de pelo menos um ticket, e nenhum ticket lista um que não
  existe;
- `INFRA-000` está sozinho na onda 1;
- toda dependência está numa onda **anterior** à do ticket;
- na mesma onda, nenhum arquivo (nem um diretório e algo dentro dele) aparece
  em dois tickets;
- forte só com motivo;
- `suite` `completa` a cada 5 ondas e na última, `area` nas outras.
No plano, diga ao usuário que as ondas foram montadas sem o script.

**Limite do nível forte:** se mais de 25% dos tickets ficarem em `forte`, o
resumo do script lista cada um com o motivo da lista fechada de
`model-routing.md`; mostre essa lista ao usuário junto com o plano.

**Ondas finas:** se o resumo avisar `Ondas de um ticket só` (5 ou mais
seguidas), mostre a cadeia ao usuário com o plano e proponha mandar o planner
rever essas dependências pela regra do estágio 5 (cada uma cita o que o
ticket anterior cria). Uma cadeia de ordem roda em série: cada onda paga a
verificação de fim de onda inteira por um ticket.

**Modo alteração, testes da base:** liste ao usuário os `testes_alterados` de
todos os tickets (arquivo e motivo). Aprovado o plano, eles podem mudar; o
resto dos testes da base fica travado (`alteracao.md`, passo 5). Antes da
pausa, rode `scripts/travados-afetados.py <documentos>` e mostre ao usuário
cada travado achado (cita um tipo dos `arquivos` do ticket e não está em
`testes_alterados`): entra em `testes_alterados` com o motivo ou é descartado
com motivo. A medição do estágio 5 foi pulada em muitas rodadas reais, e o
travado só aparecia quebrado no estágio 7. Comece pelos que citam um nome de
`muda`: são os prováveis. O script lista também os arquivos fora de `arquivos`
que citam esses nomes: cada um entra num ticket ou é descartado com motivo, e
regra usada por vários tickets ganha um dono. Aviso de ticket sem `muda`:
complete o campo pelo arquivo do ticket e rode de novo.

Mostre ao usuário: total de tickets, quantos em cada nível (forte/medio/leve), número de
ondas e tempo estimado (soma dos orçamentos de `watchdog.md` pela onda mais
lenta). **Espere aprovação explícita** antes do estágio 7, o mais caro (com
`--pequeno`, mostre o plano em uma linha e siga; ver `alteracao.md`). Se o
usuário pedir, rebaixe tickets (na `classificacao.json`, registrando em
`model-log.md`, ver `model-routing.md`) ou aplique `--economico` e reenvie ao
router; depois rode o script de novo. Aprovado, feche o 6 antes de lançar a
onda 1: marque o item, reescreva o Próximo passo para a onda 1, rode
`validar-estado.py <documentos> transicao 6 7` e commite. Com o 6 ainda em
pausa no `state.md`, uma sessão limpa retomaria pedindo a aprovação de novo,
com a onda já rodando.

## 7. implement → scaffold-implementer (paralelo por onda)

Para cada onda, em ordem:
- Lance um `scaffold-implementer` por ticket, **em paralelo e em segundo
  plano** quando a plataforma permitir, com o modelo do nível que o
  `agent-map.json` dá para aquele ticket (como lançar e o que fazer se a
  plataforma não roda em paralelo ou não escolhe modelo por chamada:
  `references/plataformas.md`). Em segundo plano, você recebe o aviso de cada
  um que termina e pode responder `status` enquanto a onda roda.
- Antes da onda 1, grave **uma vez** `.project/regras-implementacao.md`: as
  convenções do topo do índice (seção "Todos") e, se houver extensão ou
  convenção do projeto existente, uma seção por camada (`backend`, `frontend`,
  `banco`, `infra`, `interface`); o implementador lê as das camadas que os
  arquivos do ticket tocam. Atualize o arquivo só se uma regra mudar.
- O prompt do implementador é curto: o caminho de `.project/tickets/<id>.md`,
  o de `.project/regras-implementacao.md` e o modelo. As regras de código
  seguro já estão no próprio agente. Não cole regras no prompt nem mande ler a
  spec ou o `tickets.yaml` inteiros.
- Testes unitários rodados durante a onda não podem depender de banco real,
  porta fixa ou serviço externo (vários implementadores rodam ao mesmo tempo na
  mesma pasta). Testes que precisam disso ficam para o estágio 8.
- Registre o START de cada um com `scripts/runlog.py` (`watchdog.md`), na
  mesma mensagem que o lança. A cada subagente que termina, faça a
  verificação de `references/watchdog.md` nos que ainda rodam; o END dele vai
  junto da ação seguinte, nunca numa chamada só para isso.
- Ao terminar a onda, verifique pelo `suite` da onda no `agent-map.json`, com
  saída filtrada (só falhas e resumo): `area` roda só os testes e o build dos
  projetos que a onda tocou (build de uma plataforma, como mobile, só se a
  onda mexeu nela); `completa` (a cada 5 ondas e na última) roda a suíte
  inteira e os builds de todas as plataformas. Numa execução real, a suíte
  inteira a cada onda deixou o orquestrador sozinho quase metade do tempo do
  estágio 7. Falha atribuível a um ticket: relance esse ticket conforme
  o escalonamento de `model-routing.md`. Conflito de merge ou falha que não é
  de um ticket só vai para um subagente com um **ticket de correção** (fim
  deste arquivo), não para você.
- **Worktree da base certa.** Antes de lançar a onda, grave a base dela
  (`git rev-parse HEAD`) em `Base da onda:` do `state.md`. Antes de mergear a
  branch de um ticket em worktree, rode
  `git merge-base --is-ancestor <Base da onda> <branch do ticket>`: falhou, a
  worktree nasceu de outra base (ex.: o `main` do remoto) e o diff dela traria
  ou desfaria commits que não são do ticket. Não mergeie: descarte a
  worktree e relance o ticket. Em execuções reais, worktrees nascidas da base
  errada foram vistas em dois projetos.
- **Worktree não fica para trás.** Se os implementadores rodarem em worktree
  isolada (ex.: `isolation: "worktree"` no Claude Code), cada ticket
  mergeado sai na hora: `git worktree remove <caminho>` e
  `git branch -d <branch>` (ex.: `worktree-agent-…` no Claude Code). Ticket relançado ou descartado também: a worktree e a
  branch da tentativa que não vai ser mergeada saem (`-D` só para essas).
  Nunca `--force`: worktree com alteração não commitada é mostrada ao usuário.
- **Fechar a onda num comando.** Com a suíte da onda passando e o `state.md`
  já atualizado, feche e commite de uma vez:

    python <skill>/scripts/fechar-onda.py <documentos> <N> <ids que a onda fechou> && git add -A -- <caminhos desta onda> && git commit -m "scaffold(7): onda N" && git rev-parse --short HEAD

  O script valida os ids da onda ativa e confere a trava dos testes (modo
  alteração: mudanças da onda contra a `Base da onda:` e o histórico de
  liberações). Roda `git worktree prune` e
  acusa worktree de subagente que ficou, acrescenta os ids do índice a
  `.project/feitos.txt` e mostra a próxima onda (do `ondas-replano.json` ou do
  `agent-map.json`), com o nível de cada ticket e o `suite`; o sha do fim é a
  `Base da onda:` seguinte. Use esse resumo para preparar o próximo lote sem
  reler o mapa inteiro. Saiu com erro: nada foi gravado nem
  commitado; trate o que ele listou (teste travado: a conferência de
  `plano-de-teste.md`; worktree: o item acima) e rode de novo. No modo de
  documentos externos, passe `--repo <projeto>` e commite nos dois
  repositórios. Se precisar salvar só o subconjunto validado, use `--parcial`
  e mantenha o número e a base da onda. Avance após o fechamento completo.
  Numa execução real, fechar a onda à mão levava uma dezena de
  chamadas, todas no ponto em que o contexto da sessão está maior.
- **Replanejar pelo script, não à mão.** Quando um ticket é partido, nasce
  ticket novo que a rodada precisa (não o de correção, que roda na hora e fica
  fora do índice) ou as ondas do mapa acabam com trabalho sobrando: ponha as
  peças e os tickets novos no `tickets.yaml` (com `depende_de` e `arquivos`;
  peça leva o id do pai mais uma letra ou número, `FE-020a`, `BE-030C0`, e o
  script tira o pai do plano e faz quem dependia dele esperar as peças) e rode
  `scripts/ondas.py <documentos> --feitos .project/feitos.txt --a-partir <próxima onda>`
  (`--fora ARQ` para o que fica de fora de propósito, com o motivo no
  `state.md`). Ele grava `ondas-replano.json` só com os tickets em aberto,
  pelas mesmas regras de dependência e de arquivo, com o `suite` de cada onda;
  o `agent-map.json` continua o plano aprovado. Siga as ondas dele e, depois
  de outra divisão, rode de novo. O `Próximo passo` do `state.md` aponta a
  onda do replano; não é uma fila. Numa execução real, a fila escrita à mão
  juntou trilhas independentes numa série de um ticket por onda e esqueceu
  uma dúzia de tickets do mapa (o script põe de volta todo ticket em aberto).
- **Regra do projeto não troca estas.** Rotina de fim de onda, limite de
  implementadores ou ordem que o orquestrador escreve para o projeto não
  substituem o `suite` (`area`/`completa`) nem o paralelismo das ondas. Teste
  que só passa sem implementador rodando ao lado depende de banco, porta ou
  arquivo compartilhado: vai para o estágio 8, e a suíte da onda não cresce
  por causa dele. Limite de implementadores por onda que a plataforma ou o
  usuário impõe vai no `--max-por-onda N`, não numa fila.
- **Memória livre.** Antes de cada onda e de cada suíte completa (também no 8 e
  no 11), veja a memória livre da máquina. Abaixo de ~20%, replaneje com
  `--max-por-onda` menor e rode as partes da suíte uma por vez. Em execuções
  reais, implementadores e suítes em paralelo além da memória deram dezenas de
  falhas falsas por tempo esgotado e processo morto.
- **Testes que medem tempo.** Teste que falha acima de um limite curto (ex.:
  200 ms) roda numa parte separada, depois das outras, sem nada em paralelo: nem
  outra parte, nem implementador, nem rescan. Liste-os pelo nome em
  `regras-implementacao.md` ou no script de suíte do projeto, que os tira das
  outras partes; confira que a soma dos totais não mudou. Falha nessa parte é
  falha de verdade: não suba o limite nem ponha o teste na quarentena. Em
  execuções reais, eles falhavam sob a carga da própria suíte e cada rodada
  repetia partes inteiras.
- **Modo alteração:** o ticket traz a lista `docs`; o implementador atualiza
  esses documentos junto com o código.
- **Modo novo:** depois do commit da última onda, gere o `mapa-codigo.md`
  (`references/mapa-codigo.md`, "Gerar") e faça o commit
  `scaffold(7): mapa do código`. Os implementadores não editam o mapa.

## 8. tests → scaffold-tester + scaffold-implementer

Siga `references/plano-de-teste.md`:

1. **8.1 plano** — o tester gera `.project/plano-de-teste.yaml`, ligando cada
   item a um critério de aceite, fluxo, risco alto ou `security_requirements`
   (ex.: webhook sem assinatura é rejeitado, pagamento não duplica cobrança).
   Mostre só o resumo ao usuário e siga.
2. **8.2 executar** — o tester escreve os testes que faltam, roda tudo e marca
   cada item (`passou`, `falhou`, `bloqueado`, `manual`). Depois, **trave os
   testes** (`plano-de-teste.md`, "Trava dos testes"): commit, a lista
   `testes-travados.txt` e `Testes travados:` no `state.md`.
3. **8.3 corrigir** — cada `falhou` vai para um `scaffold-implementer`, que
   corrige o código (não afrouxa o teste). Depois de cada correção, a
   conferência da trava. Máximo de 2 tentativas por item; depois, pergunte
   ao usuário.
4. **8.4 relatório** — `.project/test-report.md` com totais reais, correções,
   aceites e a lista "Testes manuais a fazer". Só números que a ferramenta
   mostrou.

## 9. security → scaffold-security + scaffold-implementer

Siga `references/security.md`, parte C, na ordem:

1. **9.1 audit** — grave os comandos das ferramentas em
   `.project/security/comandos.sh`, rode esse arquivo e peça ao
   `scaffold-security` (forte) a revisão manual. Saída:
   `.project/security/findings.yaml`.
2. **9.2 triage** — `scaffold-security` classifica cada achado. Baixo e falso
   positivo justificado ficam com status `divida` ou `falso_positivo` e não
   bloqueiam; você (não o agente, que só escreve em `security/`) os copia para
   `risks.yaml` em `tech_debt`, com `origem: SECURITY-00X`.
3. Se não sobrar crítico, alto ou médio: vá para o estágio 10.
4. Crítico, alto e **médio** se corrigem, sem perguntar ("Corrigir sem
   perguntar", no fim deste arquivo). Risco que o usuário decidir aceitar vira
   registro em `.project/security/accepted.md`, uma linha que começa pelo id
   (`- SECURITY-00X: <motivo dele> (<data>)`), e `status: aceito` no
   `findings.yaml`.
5. **9.3 fix** — para cada SECURITY-00X a corrigir, escreva o ticket de
   correção `SECURITY-00X` e lance um `scaffold-implementer` no nível forte. Primeiro ele escreve o teste que
   reproduz a falha (precisa falhar), depois corrige.
6. **9.4 verify** — `scaffold-security` (não o implementador) confere os três
   critérios da parte C. Se reprovar, volta ao 9.3 com o motivo. **Máximo de
   2 tentativas de correção por ticket**; depois disso, pare e pergunte ao
   usuário o que fazer.

Commit ao fim do 9.2 (`scaffold(9): security triage`) e a cada ticket
verificado (`scaffold(9): fix SECURITY-00X`).

## 10. code-review → scaffold-reviewer (pausa só se houver decisão)

O reviewer não altera código; ele mesmo grava `.project/code-review-report.md`
com achados classificados como crítico/importante/sugestão, cada um com
arquivo e linha, e a seção "Conferido" (o que verificou e achou certo), e
responde só com o resumo.
Rode também os linters do projeto, se existirem. A segurança já foi auditada no
estágio 9: o reviewer foca em corretude e manutenção, mas ainda registra
qualquer problema de segurança que notar.

**Modo alteração com documentação do sistema:** o reviewer confere se cada
documento da "Documentação afetada" bate com o código.

### Modo alteração: impacto fora do diff

O code review lê o que mudou; o que quebra numa alteração costuma estar fora
dela: a procedure que o código novo chama, o job que lê a tabela, a
configuração de outro ambiente, o sistema que consome o contrato, as linhas
antigas com `NULL` ou formato velho. Depois do code review, lance o
`scaffold-reviewer` de novo, em outra chamada, com: o `base_commit`, o
caminho do `mapa-codigo.md`, a seção "Premissas sobre terceiros" da spec e,
com extensão, o trecho "Impacto fora do diff" das camadas carregadas
(`references/extensoes.md`). Ele lê o diff da rodada uma vez e grava
`.project/impacto.md`:

```markdown
# Impacto fora do diff

Diff: <base_commit>..<HEAD> · Atualizado: <data>

## Riscos
| id | O que pode quebrar | Fato que torna seguro | Como conferiu | Resultado | Impacto | Desfazer | Decisão |
|---|---|---|---|---|---|---|---|
| IMP-01 | pedidos antigos sem cupom (`cupom` NULL) quebram o total novo | `calcular_total` trata NULL | leu `orders/total.py:42` | não provado | alto | fácil | |

## Entre tickets
- <regra escrita em dois tickets, dois tickets que tratam o mesmo caso de
  jeitos diferentes, merge que desfez o que um ticket fez>, ou "nada"

## Conferido
- <o que olhou e achou certo, uma linha cada>
```

- **Resultado:** `provado` (conferiu o fato no código ou num teste e ele
  vale), `não provado` (não deu para conferir só lendo e testando; a coluna
  "Como conferiu" diz como a pessoa confirma, ex.: a consulta de leitura que
  ela roda no banco) ou `bug` (conferiu e o fato é falso).
- **Desfazer:** `fácil` ou `difícil` (migração que apaga ou transforma dado,
  mensagem ou arquivo que outro sistema já consumiu, dado enviado a terceiro).
- O reviewer só lê o repositório e roda testes. Nunca escreve em banco, não
  se conecta a banco ou serviço de verdade e não chama serviço externo.

Junto dos críticos do code review:

- todo `bug` e todo problema "Entre tickets" entram como críticos;
- cada `não provado` de impacto `alto` se corrige (ticket `FIX-IMPACTO-<n>`, no
  nível forte: o código passa a tratar o caso, com teste). Os `difícil`
  primeiro. Se só uma consulta ou conta do usuário responde, vai a ele com o
  "Como conferiu"; aceite dele entra na coluna "Decisão" como
  `aceito: <motivo dele>`.

O orquestrador grava a coluna "Decisão" (`FIX-IMPACTO-<n>` ou `aceito: ...`);
o reviewer não a preenche.

### Correções

Corrija os críticos e os importantes, sem perguntar ("Corrigir sem perguntar",
no fim deste arquivo): um ticket `FIX-REVIEW-<n>` por crítico, no nível forte
(`FIX-IMPACTO-<n>` para os que vêm do `impacto.md`); importantes da mesma área
podem dividir um ticket. Sugestão fica no relatório. Depois mostre o resumo ao
usuário: o que foi achado, o que foi corrigido (com o commit) e as sugestões.
Pare só se sobrar decisão dele; sem nenhuma, siga para o estágio 11.

Com os tickets do lote escritos, e antes de lançar o primeiro, rode
`scripts/travados-afetados.py <documentos> --correcoes <id> <id> ...` e leia os
travados listados: o que exige o comportamento a corrigir vai ao usuário, todos
numa pergunta só. Os aprovados entram em `testes_alterados` do ticket. Grave em
cada ticket o resultado, no campo `travados`. Ticket escrito depois do lote
passa pela mesma medição. Vale também para as correções do 9.3.

## 11. final → testes + rescan + gate

1. **Testes** → `scaffold-tester` (medio): roda a suíte completa (unitários +
   integração), atualiza o `plano-de-teste.yaml` e devolve só totais e falhas.
   Falha nova passa pela correção do 8.3.
2. **Rescan** → `scaffold-security` (medio): roda o rescan rápido de
   `references/security.md`, parte D, e devolve "nada novo" ou a lista de
   achados novos. Achado novo: triagem em outra chamada, no nível forte.
   Lance só depois que a suíte do passo 1 terminar: em paralelo, os dois
   disputam Docker e memória e dão falhas falsas.
3. **Mapa do código:** atualize-o pelo diff (`references/mapa-codigo.md`,
   "Atualizar"), depois de toda correção de código deste estágio.
4. **Gate:** antes de marcar o estágio 11, rode
   `python <skill>/scripts/validar-estado.py <documentos> gate`
   (com `--repo <projeto>` no modo externo). Confira o estado, o plano de
   teste, os achados, a trava de testes e o mapa pelo diagnóstico. Resolva os
   bloqueios e confira manualmente qualquer item inconclusivo. Os itens
   manuais indicados pelo script continuam exigindo evidência e decisão.
   Se o script estiver indisponível, confira todos os itens pelos artefatos.
   O pipeline só termina como "concluído" se:
   - todo item automatizado do plano está `passou` ou `aceito` (itens `manual`
     não bloqueiam). Modo novo: todos os testes passam. Modo alteração: as
     falhas e os intermitentes do ponto de partida seguem a regra abaixo;
   - não há achado crítico ou alto aberto. O que o usuário aceitou, com o
     motivo em `accepted.md`, não bloqueia, mas o script sai com 3
     (`com_pendencias`) e o resultado é "concluído com pendências", nunca
     "concluído". O relatório lista cada um; não pergunte de novo;
   - todo achado médio aberto está em `accepted.md`;
   - **modo alteração:** nenhuma falha de teste nova em relação ao ponto de
     partida (falha de teste de `testes-intermitentes.txt` não conta e vai
     para o relatório), e todo documento do sistema da "Documentação
     afetada" foi atualizado (os de `site` vão para o relatório como
     atualização manual);
   - `git diff --name-only <Testes travados> -- <caminhos de testes-travados.txt>` vazio:
     toda mudança em teste travado passou pela conferência da trava
     (`plano-de-teste.md`);
   - **modo alteração:** todo `bug` do `impacto.md` foi corrigido e todo
     `não provado` de impacto alto foi corrigido ou aceito;
   - o code review está sem crítico aberto. Crítico aceito pelo usuário
     entra no relatório e o resultado é "concluído com pendências";
   - o `Commit:` do `mapa-codigo.md` cobre o código: diff dele até o `HEAD`
     do código vazio.
   Se algo falhar, mostre o motivo, corrija sem perguntar ("Corrigir sem
   perguntar") e rode o gate de novo. Encerrar como "concluído com pendências"
   (registrado no relatório) é decisão do usuário, e só para o que uma
   correção não resolve.

   **Premissas abertas:** passando tudo acima, se alguma premissa sobre
   terceiros da spec (`P-0X`) não foi confirmada na conta de teste, por
   sondagem ou pelo usuário, o pipeline termina como **"concluído com
   premissas abertas"**, nunca "concluído". O relatório lista cada uma com o
   que testar no serviço real antes de produção, e a notificação ao usuário
   diz isso. Em execuções reais, rodadas que passaram no gate falharam depois
   no serviço real, exatamente numa premissa que só o simulador tinha
   exercitado.
5. **Limpeza:** não pode sobrar worktree nem branch criada pelo pipeline
   (estágio 7 e tickets de correção dos estágios 8 a 11). Confira
   `git worktree list` e as branches das worktrees do pipeline (no Claude
   Code, `git branch --list "worktree-agent-*"`): o que está
   mergeado sai como no estágio 7; o que não está vai para as pendências do
   relatório e é mostrado ao usuário.
6. Gere `.project/pipeline-report.md`: estágios, modelos usados, tokens por
   estágio (somados do `runs.log`), escaladas,
   resultado dos testes, resumo de segurança (achados por severidade:
   corrigidos, aceitos, em dívida), resumo do plano de teste (itens por status),
   as premissas sobre terceiros ainda abertas (com o que cada uma pode mudar),
   no modo alteração os riscos fora do diff que ficaram aceitos ou não
   provados (os `difícil` primeiro, com o "Como conferiu" de cada um),
   e a lista "Testes manuais a fazer", pendências.
7. **Histórico:** escreva a entrada da rodada no topo de `historico.md`
   (`references/historico.md`), a partir do relatório e do `state.md`.
   Commit final.

## Depois do gate: testes manuais

O gate não prova o que só a pessoa ou a conta real mostram (tela com dados
reais, documento emitido, PDF). Quando o usuário executar os testes manuais,
ou pedir que você os acompanhe, e um caso falhar:

1. Ticket de correção `FIX-MANUAL-<n>` (fim deste arquivo), com o caso do
   plano manual e os tickets de origem; medio e, na 2ª tentativa, forte.
   START e END no `runs.log`, como no pipeline.
2. Depois da correção: o teste da área e o caso manual de novo.
3. `pipeline-report.md` ganha (ou atualiza) a seção "Testes manuais": data,
   casos executados, defeitos e correções, premissas respondidas. Premissa
   respondida também vai para `sondagens.md`.
4. `historico.md`: a linha `Depois do gate:` da entrada da rodada ganha o
   `FIX-MANUAL-<n>` e o que ele corrigiu.
5. `state.md`: pendências e próximo passo. Commit
   `scaffold(11): fix MANUAL-<n>`.

## Corrigir sem perguntar

Defeito que a rodada achou se corrige; não pergunte "corrigir ou aceitar". Vale
para falha de teste (8 e 11, e falha de onda), achado de segurança crítico, alto
ou médio (9 e rescan), crítico e importante do code review, `bug`, "Entre
tickets" e `não provado` de impacto alto (10), e bloqueio do gate. Em execuções
reais, quase toda essa pergunta teve a mesma resposta (corrigir), e a rodada
ficava parada à espera dela.

Pergunte antes só quando a correção:

- muda regra de negócio, contrato publicado ou comportamento fora do que a
  rodada pediu;
- apaga ou transforma dado, ou não dá para desfazer;
- muda teste travado sem autorização ("Trava dos testes" em
  `plano-de-teste.md` continua valendo);
- já falhou 2 vezes (no Claude Code, ofereça o Fable: `model-routing.md`);
- depende de algo que só o usuário tem (conta, credencial, dado real).

Junte essas perguntas numa só, cada uma com a sua recomendação, e siga com o que
não depende delas. Aceitar risco, bug ou falha de teste continua sendo decisão
do usuário: nunca marque `aceito` por conta própria para seguir em frente.

## Ticket de correção (implementador fora da onda)

Sempre que um `scaffold-implementer` for lançado fora de um ticket do estágio 5
(conflito de merge, falha da onda que não é de um ticket só, item do plano
de teste, achado de segurança, crítico do code review ou do impacto fora do
diff, falha nova no estágio
11, teste manual depois do gate),
escreva antes `.project/tickets/<id>.md`, com até ~2 mil caracteres:

- **id:** `FIX-<origem>` (ex.: `FIX-TP-007`, `FIX-REVIEW-3`, `FIX-IMPACTO-1`,
  `FIX-MERGE-2`, `FIX-MANUAL-1`) ou o próprio `SECURITY-00X`;
- **origem:** o item, achado, ticket ou onda que gerou a correção;
- **problema:** a falha resumida (erro, arquivo:linha, saída filtrada);
- **arquivos:** os que ele pode mexer (os do ticket de origem e os apontados
  pela falha);
- **muda:** os nomes que a correção altera, em crase, ou `nada`. Coluna ou
  migração nova: ponha também o nome da tabela. Só o valor de um texto: a chave
  dele;
- **travados:** os que o usuário liberou (também em **testes_alterados**, em
  crase), ou `nenhum impede a correção`, depois de ler a saída do
  `travados-afetados.py --correcoes`. Com `testes-travados.txt`, o
  `runlog.py start` do implementador recusa `FIX-*` e `SECURITY-*` sem `muda`
  e `travados`: em execuções reais, a correção parava no meio por um travado
  que a medição tinha mostrado, ou que ninguém mediu;
- **teste:** o que precisa passar no fim (o do item, o de reprodução ou a
  suíte da área);
- **critério:** quando está corrigido;
- **reconhecimento:** (só `FIX-*`) o caminho do reconhecimento (abaixo), ou
  `dispensado: <motivo>` quando a causa foi provada por um teste ou uma saída
  vista. O `runlog.py start` do implementador recusa o `FIX-*` sem esse campo
  e sem `reconhecimento-<id>.md` na pasta de documentos: em execuções reais,
  o ticket escrito sem reconhecimento trazia afirmações erradas sobre o código.

Ticket com mais de 8 arquivos se divide, antes de lançar, em partes sem arquivo
em comum; o `runlog.py start` recusa acima disso, salvo a linha `grande:` com o
motivo.

O ticket de correção não entra no `tickets.yaml`. O implementador o trata
como qualquer ticket: no prompt, o caminho dele, o de `regras-implementacao.md`
e o modelo; mexe só nos arquivos listados. Modelo: o da regra do estágio de
origem (8.3, 9.3, 10); sem regra (merge, falha da onda), medio e, na 2ª
tentativa, forte. Registre o START com `scripts/runlog.py` e esse id.

Antes de escrever o ticket de correção, faça o **reconhecimento** (abaixo)
quando a causa não estiver provada por um teste ou uma saída que você viu.

## Reconhecimento (antes de ticket escrito pelo orquestrador)

O ticket que o orquestrador escreve (de correção, ou a divisão de um ticket
que travou ou bateu o limite) parte do que ele supõe do código, e numa
execução real essas suposições foram derrubadas pelo implementador várias
vezes, depois de pago o trabalho. Quando o ticket mexe em arquivo existente
grande (mais de ~1.500 linhas), em vários arquivos, ou a causa não está
provada, lance antes um `scaffold-architect` (medio) em **modo
reconhecimento**, com o caminho de saída `.project/reconhecimento-<id>.md` e
as suposições que você tem, uma por linha. Ele só lê o código (não tem shell)
e grava:

- arquivos e linhas que o ticket muda, e o molde a seguir (`arquivo:linha`);
- chamadores e testes que cobrem esses pontos, inclusive os travados;
- cada suposição sua: confirmada ou derrubada, com `arquivo:linha`;
- de onde vem cada dado que o ticket usa quando a dependência ainda não existe
  (o ticket depende de algo de outro ticket que não rodou?);
- a divisão proposta, se passar dos limites do estágio 5.

Escreva o ticket a partir do reconhecimento e cite-o (no ticket de correção,
no campo **reconhecimento:**, que o `runlog.py start` exige). Registre no `runs.log`
como `reconhecimento <id>`. Nas execuções reais, os tickets que passaram por
reconhecimento não travaram, e os que não passaram foram os que voltaram.

**Do tamanho de uma passagem.** Um reconhecimento cobre um ticket, com até 5
suposições; com mais (uma onda inteira, um ticket com muitas áreas), lance
dois ou mais em paralelo, cada um com a sua parte e o seu arquivo de saída. O
nível é medio (`model-routing.md`), passado de forma explícita: o agente tem
o forte como padrão na definição. Numa execução real, os reconhecimentos
saíam em forte e com a onda inteira, batiam o limite de turnos, voltavam
parciais e pagavam uma segunda passagem.

O mesmo vale para as suas perguntas sobre o código fora de um ticket: mais de
duas leituras seguidas de código, diff ou testes viram um reconhecimento com a
pergunta como suposição (`SKILL.md`, "Custo").
