# Changelog

Todas as mudanças relevantes do molbytes.scaffold.

## v0.42.0

- Testes que medem tempo rodam numa parte separada da suíte, depois das outras e
  sem nada em paralelo. Em execuções reais, eles falhavam sob a carga da própria
  suíte, e partes inteiras eram repetidas.

## v0.41.0

- `runlog.py start` do implementador recusa ticket de correção (`FIX-*` e
  `SECURITY-*`) sem os campos `muda` e `travados`, quando há testes travados. Em
  execuções reais, a medição do `travados-afetados.py --correcoes` era pulada ou
  lida por cima, e a correção parava no meio à espera de uma liberação.
- Ticket de correção: coluna ou migração nova leva o nome da tabela em `muda`;
  mudança só no valor de um texto leva a chave.
- Plano de teste (8.1): item para a ação que cancela ou troca algo com trabalho
  em andamento, e para o campo editável do qual algo já foi criado. Em execuções
  reais, o que foi cancelado voltava quando o trabalho em andamento falhava.

## v0.40.0

- Gate: achado crítico ou alto que o usuário aceitou, com `status: aceito` e o
  motivo em `accepted.md`, não bloqueia mais. O `validar-estado.py gate` sai com
  3 (`com_pendencias`) e a rodada termina como "concluído com pendências", nunca
  "concluído". Sem motivo, ou ainda `aberto`, continua bloqueando. Antes, o gate
  acusava de novo em cada ciclo o que o usuário já tinha decidido.

## v0.39.0

- Defeito achado se corrige sem perguntar: falha de teste, achado de segurança
  crítico, alto ou médio, crítico e importante do code review, impacto fora do
  diff e bloqueio do gate. A pausa fixa do estágio 10 e a pergunta "corrigir ou
  aceitar" do 9 saem. O usuário ainda decide quando a correção muda regra de
  negócio, não se desfaz, mexe em teste travado, falhou 2 vezes ou depende de
  algo que só ele tem, e só ele aceita um risco. Em execuções reais, a resposta
  era quase sempre "corrigir", e a rodada parava à espera dela.
- `validar-estado.py` (transição do 8, 9 e 10, e gate) bloqueia teste criado por
  uma correção e fora de `testes-travados.txt`, mesmo que `Testes travados:` já
  tenha avançado. Em execuções reais, isso só aparecia no gate do 11.
- `travados-afetados.py --correcoes <ids>` mede os travados de um lote de
  correções antes de lançar, para as liberações irem numa pergunta só.
- Estágios 7, 8 e 11: com pouca memória livre, menos implementadores por onda e
  suíte em partes, uma por vez.
- Claude Code: Fable como último recurso para o ticket que falhou em forte, só
  com o sim do usuário. O `runlog.py start` recusa sem `Fable autorizado:
  <ticket>` no `state.md`.
- Modelos sempre na versão mais nova: nome curto onde existe e, no Codex, a
  lista de modelos conferida no início da rodada. `runlog.py end --modelo`
  grava o ID exato.
- Estágio 9: os arquivos que o semgrep leu só em parte ficam em
  `security/semgrep-parcial.txt` e passam pela revisão manual.

## v0.38.0

- Ticket ganha o campo opcional `muda`: os nomes que ele remove, renomeia ou
  altera. O `travados-afetados.py` procura cada um nos testes travados, também
  dentro de texto (chave de tradução, dublê de interface), e nos arquivos fora
  de `arquivos`, dizendo de que outro ticket são. Ticket com código existente
  sem o campo vira aviso. Em execuções reais, a busca só pelo nome do tipo dava
  centenas de avisos e não achava o teste que lia uma chave pelo nome.

## v0.37.0

- Estágio 5: ticket que cria entrada num conjunto (ferramenta, rota, tela,
  registro, coluna) procura os testes e scripts que listam ou contam esse
  conjunto. Em execuções reais, a contagem num teste travado só quebrava com a
  onda em curso.
- Estágio 5: formato de resposta ou de erro de outro sistema usado em teste
  cita a fonte (código que o produz, especificação ou sondagem); sem fonte, é
  premissa aberta. Em execuções reais, os testes passavam com um formato que o
  sistema real não produz.
- Implementador e testador: teste não mexe em registro que outro teste usa, e
  o que captura algo do processo inteiro filtra pelo próprio id ou roda fora do
  paralelo.
- Estágio 11: o rescan só começa depois que a suíte termina. Em paralelo, os
  dois disputavam Docker e memória e davam falhas falsas.

## v0.36.0

- `runlog.py start` recusa o ticket de correção do implementador que lista
  mais de 8 arquivos: divida em partes sem arquivo em comum ou registre o
  motivo na linha `grande:`. Em execuções reais, correções grandes paravam no
  limite de turnos no meio, e cada parcial custava uma tentativa inteira.

## v0.35.0

- Plano de teste: valor, estado, data ou contagem que aparece em mais de um
  lugar ganha um item automatizado que compara as saídas entre si. Em
  execuções reais, cada saída tinha o seu teste e nenhum comparava as duas.
- Estágio 5: tela ou fluxo que mais de um papel de acesso alcança leva um
  critério de aceite por papel, testado com a fonte de dados real dele. Em
  execuções reais, a tela só funcionava para o dono dos dados.
- Estágio 5: ticket que muda regra, limite, plano, nome ou caminho de tela
  procura o termo antigo em traduções, e-mails e documentos, e o critério de
  aceite é o comando que prova o fim dele. Em execuções reais, a regra mudava
  e os textos continuavam a descrever a antiga.

## v0.34.0

- `validar-estado.py transicao`: ao fechar os estágios 8, 9 e 10, confere
  também o plano de teste e a trava (item automatizado sem passar ou aceitar,
  `teste:` fora de `testes-travados.txt`, travado que mudou). Em execuções
  reais, essas divergências só apareciam no gate do 11.
- Plano de teste: item que é a suíte inteira, um build ou outro comando usa
  `teste: "suite: <comando>"`. O script o lista para conferência manual, em vez
  de tratar o comando como caminho de arquivo.
- Estágio 9: os comandos exatos das ferramentas ficam em
  `security/comandos.sh`, e o rescan do 11 roda esse mesmo arquivo. A
  transição do 9 bloqueia sem ele. Numa execução real, o rescan reconstruiu a
  configuração e varreu pastas excluídas na auditoria.
- Estágio 5: mais de ~10 tickets previstos são divididos em lotes, um planner
  por lote, em sequência. O planner grava cada ticket ao fechá-lo, antes de
  medir o próximo. Em execuções reais, ele parava no limite de turnos com o
  levantamento ainda não gravado.

## v0.33.0

- Atualização do mapa do código: o orquestrador grava a lista do diff em
  `<documentos>/mapa-diff.txt` e passa o caminho ao architect, que não tem
  shell. O `runlog.py start` do `scaffold-architect` num ticket `MAPA*`
  recusa quando o mapa já tem `Commit:` e a lista falta ou está vazia. Em
  execuções reais, a regra de passar a lista estava escrita e foi pulada: o
  architect decidiu por pistas e pediu segunda passagem.
- Tester, security e reviewer não terminam o turno com processo em segundo
  plano: esperam o fim dele, com tempo limite, ou param o processo e dizem
  isso no relatório. A resposta "parcial, à espera do segundo plano" conta
  como falha. Em execuções reais, o resultado chegava depois do relatório e
  a retomada colidia com o processo no mesmo arquivo.

## v0.32.0

- `scripts/travados-afetados.py` (estágio 6): antes da pausa de aprovação,
  lista por ticket os testes travados que citam um tipo dos `arquivos` do
  ticket e não estão em `testes_alterados`; cada um vai ao usuário para
  entrar com motivo ou ser descartado com motivo. A regra de medir os testes
  dos símbolos no estágio 5 foi quebrada em muitas rodadas reais, e o travado
  só aparecia quebrado na implementação.
- `runlog.py tokens --id <id> <N>` completa o END gravado com `?` quando o
  total chega depois. Em segundo plano, o relatório do subagente pode chegar
  antes do aviso de término, que é onde vem o total: o END sai na hora, com
  `--sem-tokens`, e ganha o número quando o aviso chega.
- O `ondas.py` avisa quando um ticket cita um id de regra da spec (`RN-`,
  `RF-`, `D-`, `CA-`) sem trazer a frase dela. O ticket deve copiar os trechos
  da spec, não referenciá-los; o aviso vai ao usuário com o plano.
- O ticket de correção ganha o campo **reconhecimento:** (o caminho do
  reconhecimento, ou `dispensado: <motivo>` quando a causa foi provada por um
  teste ou uma saída vista), e o `runlog.py start` recusa o `FIX-*` sem ele.
  Em execuções reais, o ticket escrito sem reconhecimento trazia afirmações
  erradas sobre o código.

## v0.31.0

- O relatório entregue fecha a tentativa: o END é gravado na hora, mesmo
  quando a plataforma diz que o subagente ainda espera trabalho próprio em
  segundo plano, e essa sobra é conferida ali mesmo. Numa execução real, o
  orquestrador encerrou o turno esperando o processo de um agente que já
  tinha entregado; nenhum aviso chegou e a rodada ficou parada a noite toda.
- Antes de encerrar o turno com START aberto, o orquestrador confere cada
  tentativa e diz até quando cada uma deveria terminar. Um `status` mandado
  por plugin segue a mesma verificação.
- `runlog.py end --duracao-ms`: os minutos saem da duração que a plataforma
  mediu, e um END gravado 5 min ou mais depois do fim ganha a nota do atraso.

## v0.30.0

- Registra um ID por tentativa no log e associa resultados sobrepostos ao
  lançamento certo. Mantém a leitura dos registros antigos.
- Confere a retomada, as transições e as condições verificáveis do gate final
  com um script que lê os artefatos da rodada.
- Um estágio com pausa só fecha na aprovação. O `runlog.py start` recusa o
  papel cujo estágio o `state.md` ainda não abriu: numa execução real, uma onda
  saiu com o estágio anterior ainda em pausa no estado, e a retomada pediria a
  aprovação de novo.
- O validador reconhece ciclos subdivididos (`R5b1`, `R5b2`) e usa o mais novo
  pelo nome, mesmo quando o fechamento do anterior vem depois no arquivo.

## v0.29.0

- Corrige o fechamento da onda quando um teste aprovado mudou numa onda
  anterior e valida os tickets concluídos contra o plano ativo.
- Revalida dependências e requisitos de segurança após divisão ou exclusão,
  preserva caminhos entre aspas e prioriza a cadeia de dependências.
- Arquiva o progresso, a base de testes e a telemetria da rodada com um comando.
- No Codex, valida os modelos usados no lote. O modo econômico preserva o nível
  leve e o nível exigido pelos riscos da implementação.
- Testa duas rodadas com IDs reutilizados em CI no Windows e no Linux.

## v0.28.0

- **Verificação de modelo no Codex:** antes de cada delegação, o orquestrador
  roda `verificar-modelo-codex.py`, que valida o agente, o nível, o piso da
  tarefa e o mapa `leve`/`medio`/`forte`, e devolve o nome exato do modelo.
  O estágio 9 exige forte. O Codex verifica os IDs quando expõe sua lista de
  modelos. Uma chamada valida a onda inteira e fornece os modelos para
  delegação e `runs.log`.

## v0.27.0

- **Fechar a onda num comando** (`scripts/fechar-onda.py`, estágio 7): depois
  da suíte da onda, o script confere a trava dos testes (modo alteração: o que
  mudou fora dos `testes_alterados` dos tickets da onda), roda `git worktree
  prune` e acusa worktree de subagente que ficou, acrescenta os ids do índice
  a `feitos.txt` (sem repetir; ticket de correção fica de fora) e mostra a
  próxima onda com nível e `suite`, do `ondas-replano.json` ou do
  `agent-map.json`. Com problema, sai com código 1 sem gravar nada; o commit
  vai no mesmo comando. Numa rodada longa, fechar a onda à mão levava uma
  dezena de chamadas do orquestrador, no ponto em que o contexto da sessão
  está maior.
- **Menos chamadas do orquestrador** (`SKILL.md`, "Custo"; `watchdog.md`):
  cada chamada relê o contexto inteiro, então comandos independentes vão
  juntos. O START do `runlog.py` vai na mesma mensagem que lança o subagente
  e o END junto da ação seguinte, nunca numa chamada só para isso. Numa
  rodada longa, três de cada quatro chamadas levavam uma ferramenta só, e as
  que só gravavam o runlog eram um décimo do custo da sessão principal.
- **Investigar é reconhecimento** (`SKILL.md`, "Custo"; `stages.md`): mais de
  duas leituras seguidas de código, diff ou testes viram um reconhecimento,
  que grava a resposta em arquivo. Uma chamada do orquestrador custava o que
  cinco a sete de um subagente custam, e ele passava um quinto da sessão
  lendo código.
- **Reconhecimento em medio e do tamanho de uma passagem**
  (`model-routing.md`, `stages.md`): linha própria na tabela (forte só depois
  de duas passagens parciais), nível passado de forma explícita (o agente tem
  o forte como padrão) e um ticket com até 5 suposições por chamada; mais que
  isso, vários em paralelo. Os reconhecimentos saíam em forte com a onda
  inteira, batiam o limite de turnos e pagavam uma segunda passagem.
- **END do runlog com tokens** (`runlog.py`): `end` não grava sem
  `--tokens`; quando a plataforma não mostra total, `--sem-tokens` grava `?`
  de propósito. Um terço dos END saía sem tokens, e a calibração por custo
  ficava sem dado.
- **Retomada que lê pouco** (`SKILL.md`): só a seção da plataforma do
  `plataformas.md` e, com `Documentos:` válido no `state.md`, sem reler o
  `documentos.md`; o que a retomada lê fica em todas as chamadas da sessão.
- **`testes_alterados` no índice** (`ondas.py`): o leitor do `tickets.yaml`
  guarda a lista, nas formas `- caminho: motivo`, `[caminho]` e
  `- arquivo: caminho` com `motivo:` embaixo; campo mais recuado dentro de um
  item de lista não corta mais a lista.

- **Replano do estágio 7 pelo script** (`ondas.py --feitos`, estágio 7):
  quando um ticket é partido, nasce ticket novo ou as ondas do mapa acabam com
  trabalho sobrando, as ondas que faltam saem do `ondas.py`, pelas mesmas
  regras de dependência e de arquivo, em `ondas-replano.json`; o
  `agent-map.json` continua o plano aprovado. Entram todos os tickets em
  aberto; o pai partido sai e quem dependia dele espera as peças; `--fora`
  deixa tickets de fora de propósito (e quem depende deles, com aviso);
  `--max-por-onda` limita a onda. A onda que fecha grava os ids em
  `feitos.txt`. Numa rodada longa, a fila escrita à mão depois do fim do mapa
  juntou trilhas independentes em ondas de um ticket só e esqueceu uma dúzia
  de tickets do mapa.
- **Regra do projeto não troca o `suite` nem o paralelismo** (estágio 7):
  rotina de fim de onda que o orquestrador escreve para o projeto não
  substitui `area`/`completa`. Teste que só passa sem implementador ao lado
  vai para o estágio 8.
- **Comentário depois de lista no `tickets.yaml`** (`ondas.py`):
  `depende_de: [A, B]  # motivo` virava a dependência `B]` e o mapa não saía.

## v0.25.0

- **Contexto alto vira ponto de compactação** (`SKILL.md`, "Estado e
  compactação"): quando a plataforma ou uma extensão avisa que o contexto da
  sessão está alto, o orquestrador termina o passo em andamento, grava o
  `state.md`, commita e oferece a sessão limpa, como nos pontos fixos. Entre
  dois pontos fixos a conversa crescia até a compactação automática, que no
  meio de um estágio custa mais e perde o que não foi gravado.
- **Compactação automática mais cedo no Claude Code** (`plataformas.md`):
  `autoCompactWindow` para janelas de 1M de tokens.

## v0.24.0

Mais lições das mesmas rodadas longas (ainda sem execução real destas mudanças):

- **Intermitentes da base em quarentena** (`alteracao.md`, `plano-de-teste.md`):
  no modo alteração, a suíte da base roda duas vezes; o que falha numa e passa
  na outra vai para `testes-intermitentes.txt` e não bloqueia, não gera
  correção nem repete a suíte inteira. Intermitente da rodada é falha dela e vira
  correção. Antes de outra suíte inteira, a classe que oscilou roda cinco vezes
  junto da suíte da área.
- **Testes da base travados desde o estágio 7** (`alteracao.md`, estágios 5 e
  6): o que uma rodada anterior provou não muda calado. Ticket que precisa
  mudar um teste da base o lista em `testes_alterados` com o motivo, e o plano
  do estágio 6 mostra a lista ao usuário.
- **"Concluído com premissas abertas"** (estágio 11): premissa sobre terceiros
  não confirmada encerra a rodada assim, nunca como "concluído", com o que
  testar no serviço real antes de produção. Rodadas que passaram no gate
  falharam depois numa premissa que só o simulador tinha exercitado.
- **Worktree da base certa** (estágio 7): `Base da onda` no `state.md` e
  `git merge-base --is-ancestor` antes de mergear a branch de um ticket;
  worktree nascida de outra base é descartada e o ticket relançado.
- **Espera com prazo** (implementer, `watchdog.md`): comando longo sempre com
  tempo limite e log por processo; "aguardando" além de 2x o tempo esperado é
  conferido no processo, não aceito como estado.

## v0.23.0

Lições de duas rodadas longas de estágio 7, em dois sistemas diferentes
(ainda sem execução real destas mudanças):

- **`scripts/runlog.py`** (`watchdog.md`): o `runs.log` passa a ser escrito
  por script. `start` carimba a hora; `end` calcula os minutos pelo relógio a
  partir do START aberto e só aceita `ok`, `parcial`, `travado` ou `falhou`;
  turnos e motivo vão num campo de nota no fim da linha; `abertos` dá o que o
  `status` mostra. Escrito à mão, o log perdeu a forma: minutos viraram
  turnos, o status ganhou frases e linhas perderam a data.
- **Ondas finas** (`ondas.py`, estágios 5 e 6): o resumo avisa quando 5 ou
  mais ondas seguidas têm um ticket só, e o plano mostra a cadeia ao usuário.
  O planner só põe dependência quando o ticket usa o que o outro cria, e diz
  o quê no arquivo do ticket: uma cadeia de ordem pôs a maior parte do
  estágio 7 em série.
- **Verificação de fim de onda pelo `suite`** (`ondas.py`, estágio 7): cada
  onda do `agent-map.json` leva `area` (só os testes e builds do que ela tocou)
  ou `completa` (a cada 5 ondas e na última). A suíte inteira a cada onda
  deixava o orquestrador sozinho boa parte do estágio.
- **Ticket medido no código** (estágio 5, planner): no modo alteração, antes
  de fechar o ticket, linhas, chamadores e testes dos símbolos que ele muda;
  os que mudam entram em `arquivos`, e acima dos limites o ticket é dividido
  já no plano, com o molde em `arquivo:linha`. Tickets sobre arquivos grandes
  que não foram medidos viraram várias partes no estágio 7.
- **Reconhecimento** (`stages.md`, `scaffold-architect`): antes de o
  orquestrador escrever um ticket de correção ou dividir um ticket sobre
  arquivo grande, ou quando a causa não está provada, o architect lê o código
  e grava `reconhecimento-<id>.md`: linhas, molde, chamadores, testes, cada
  suposição do orquestrador confirmada ou derrubada. Era feito por fora e
  funcionou; as suposições não conferidas eram as que voltavam.

## v0.22.0

Comandos digitados em português ou inglês (ainda sem execução real):

- **Palavras e flags nos dois idiomas** (`SKILL.md`): `continue`, `approved`,
  `changes:`, `Change:`, `--until`, `--no-design`, `--economy` e `--small` valem
  como `continuar`, `aprovado`, `ajustes:`, `Alteração:`, `--ate`,
  `--sem-design`, `--economico` e `--pequeno`. O `state.md` grava a forma em
  português.
- **Prefixo `Alteração:` ou `Change:`** escolhe o modo alteração sem perguntar
  (`alteracao.md`). Os READMEs já mostravam o prefixo, mas a skill não tinha
  regra para ele.
- Instruções e arquivos gerados continuam em português; o comando com barra tem
  um nome só, em inglês.

## v0.21.0

Regras que eram só texto viram conferência, a entrevista aproveita o
contexto e mudança pequena custa menos (ainda sem execução real):

- **Trava dos testes por commit** (`plano-de-teste.md`): no fim do 8.2, commit
  dos testes, `.project/testes-travados.txt` e `Testes travados: <sha>` no
  `state.md`, com o sha tirado do git. Depois de cada correção, o
  orquestrador roda `git diff --name-only` nos travados; teste mudado sem o sim
  do usuário vai a ele (aceitar ou desfazer). O implementador não edita teste
  travado: responde `TESTE ERRADO:`. O reviewer confere o diff, skip novo e
  exclusão no runner, e o gate exige o diff vazio.
- **Entrevista com contexto** (estágio 1): lê o `CLAUDE.md`/`AGENTS.md`, o topo
  do `historico.md` e as convenções do mapa; o que já está decidido vira
  confirmação com a fonte (até 4 numa pergunta). `qa.json` ganha `fonte` em
  cada resposta e o histórico, a linha `Entrevista:`.
- **`--pequeno`** (`alteracao.md`): alteração de até 3 tickets. Até 4
  perguntas, spec curta (a aprovação continua), sem design, `INFRA-000` só se
  mexer em dependência, estágio 6 sem a pausa de custo e compactação só nos
  estágios 2 e 9. Testes, segurança, code review, impacto e gate iguais.
  Passou de 3 tickets, o pipeline pergunta.
- **`SALVAGUARDAS.md`**: cada regra com o nível que a aplica (script,
  ferramentas, pausa, prompt), onde está e as falhas conhecidas.

## v0.20.0

Impacto fora do diff no modo alteração (ainda sem execução real). O code
review lê o que mudou, mas numa alteração o que quebra costuma estar fora:
a procedure que o código chama, o job que lê a tabela, a configuração de
outro ambiente, quem consome o contrato, as linhas antigas.

- Estágio 10, depois do code review: o `scaffold-reviewer` (forte; econômico:
  medio) lê o diff da rodada inteira (`base_commit..HEAD`) uma vez, com o
  mapa do código, e grava `.project/impacto.md`. Cada risco diz o fato que
  torna a mudança segura e o resultado da conferência (`provado`, `bug` ou
  `não provado`, com como a pessoa confirma), o impacto e se é difícil de
  desfazer. Procura também problemas entre tickets (regra duplicada, casos
  tratados de jeitos diferentes, merge que desfez um ticket).
- Só lê e roda testes: nunca escreve em banco nem se conecta a banco ou
  serviço de verdade.
- `bug` e problema entre tickets viram críticos (`FIX-IMPACTO-<n>`); cada
  `não provado` de impacto alto vai ao usuário: corrigir ou aceitar.
- O gate do estágio 11 confere o `impacto.md`, e o `pipeline-report.md` lista
  os riscos aceitos ou não provados, os difíceis de desfazer primeiro.
- Extensões podem colar no prompt dessa chamada onde procurar dependências
  escondidas de cada stack (`extensoes.md`, contrato 1, só acréscimo).

## v0.19.1

Três reforços pequenos (ainda sem execução real):

- `scripts/ondas.py` confere a cobertura dos requisitos de segurança: com
  `risks.yaml` na pasta de documentos, todo item de `security_requirements`
  precisa estar em `security_reqs` de algum ticket, e nenhum ticket lista um
  que não existe. Antes era só regra no prompt do estágio 5; agora o erro
  volta para o planner, como dependência que não existe. O leitor também
  aceita valor entre aspas seguido de comentário.
- O relatório do code review ganha a seção "Conferido": o que o revisor
  verificou e achou certo. Sem ela, "nenhum crítico" não diz se a área foi
  olhada.
- Notificação push quando o pipeline para esperando o usuário depois de
  trabalho feito sem ele (pausas, escaladas, falha, gate, fim), se a
  plataforma tiver a ferramenta (no Claude Code, `PushNotification`).

## v0.19.0

Histórico das rodadas, para saber quando e por que o sistema mudou sem abrir
fase por fase (ainda sem execução real):

- `.project/historico.md` (`references/historico.md`): uma entrada por
  rodada, a mais nova no topo, com até ~10 linhas: pedido, modo, commits,
  áreas (com os nomes de "Módulos" do mapa), decisões, o que ficou de fora,
  premissas abertas e o resultado do gate.
- Escrito pela sessão principal, sem subagente, no fim do estágio 11; a
  correção de teste manual acrescenta a linha `Depois do gate:`.
- Mudanças feitas fora do pipeline: no começo da rodada nova, se o mapa
  achar diff, entra uma entrada `fora do pipeline` com os commits e as áreas.
- Lido no começo de cada rodada nova (as 3 entradas do topo) e pelo
  architect no estágio 2: se a alteração muda uma decisão registrada, a spec
  diz qual, de que fase e por que.
- Projetos com fases de antes do histórico: a skill propõe montar uma
  entrada por fase a partir dos relatórios.
- Fica na raiz da pasta de documentos, como a `spec.md` e o mapa.

## v0.18.1

Ponto de partida do modo alteração em projeto sem git ou com mudanças não
commitadas (antes, depois do `git init` não havia commit para o
`base_commit` nem para o `Commit:` do mapa, e o código antigo contava como
mudança da rodada, inclusive nos achados de segurança):

- Sem git ou sem commit: `git init`, `.gitignore` das regras gerais, o
  usuário confere a lista do que entra e a skill faz o commit local
  `scaffold(0): ponto de partida`, sem a pasta de documentos.
- Com alterações não commitadas: a skill não começa; o usuário escolhe entre
  ela commitar como estão ou ele commitar ou guardar com `git stash`.

## v0.18.0

Mapa do código, para cada rodada não redescobrir o sistema do zero (ainda
sem execução real):

- `.project/mapa-codigo.md` (`references/mapa-codigo.md`): visão e comandos,
  estrutura, pontos de entrada, módulos, contratos, arquivos de registro e
  convenções. É um índice, com caminho em cada item e sem código copiado nem
  segredo, de até ~15 mil caracteres. O mapa diz onde olhar; quem decide ou
  altera lê o código que ele aponta.
- Carimbo `Commit:` (último commit de código mapeado). Quem lê confere o diff
  desde ele, e área com arquivo no diff se confirma no código.
- Gerado pelo `scaffold-architect` (medio) antes do estágio 1 no modo
  alteração e no fim do estágio 7 no modo novo. Atualizado pelo diff, só nas
  seções afetadas, no estágio 11 e no começo de cada rodada nova, se o código
  mudou fora do pipeline. Os implementadores não editam o mapa (todos da
  onda mexeriam no mesmo arquivo).
- Lido no grill-me (alteração), pelo architect (estágio 2), pelo planner
  (`arquivos`, arquivos de registro e trecho copiado em cada ticket) e pelo
  tester ("Comandos").
- Gate do estágio 11: não fecha como "concluído" se o mapa não cobre o
  código atual. Na rodada nova, o mapa fica na raiz, como a `spec.md`.
- `state.md` ganha `Mapa do código:`; orçamentos do mapa em `watchdog.md` e
  nível em `model-routing.md`.
- Extensões carregam antes do mapa do código e podem acrescentar trecho ao
  prompt dele (onde olhar em cada stack); o formato do mapa não muda.

## v0.17.0

Ajustes de uma execução real no modo alteração (integração com serviço
externo). O gate passou com toda a suíte verde, mas os testes manuais acharam
defeitos depois dele, a maioria de premissas sobre o serviço que a conta de
teste respondia no mesmo dia:

- **Premissas sobre terceiros:** a spec ganha a seção "Premissas sobre
  terceiros" (id, o que se supõe, como confirmar, o que muda se for falsa). No
  fim do estágio 3, com conta de teste disponível, o `scaffold-tester` sonda
  as premissas (só conta de teste, operações reversíveis, credencial fora dos
  arquivos) e grava `sondagens.md`; premissa negada volta à spec com
  aprovação do usuário. Simuladores de serviço externo reproduzem as
  respostas gravadas, inclusive os erros. Premissa aberta vira item `manual`
  do plano e entra no relatório final.
- **Arquivos de registro** (rótulos, traduções, categorias, listas de
  contrato) com um ticket dono: o dono depende de todos os tickets que criam
  valores para ele (no caso real, as chaves criadas em ondas seguintes
  chegaram cruas à tela).
- **Depois do gate:** defeito de teste manual vira ticket `FIX-MANUAL-<n>`,
  com START/END no `runs.log` e a seção "Testes manuais" no
  `pipeline-report.md`.
- "Testes manuais a fazer" começa por "Preparar o ambiente" (migrações,
  dados, configuração, contas de teste).
- `runs.log`: o END é gravado assim que o subagente termina, com o total de
  tokens do resultado (gravados em lote, 36 de 45 saíram com `?`).
- Rodada nova: vai para a raiz também quando o projeto tem fases em
  subpastas de antes da 0.16 ou uma rodada antiga sem `state.md`.
- Estágio 9: numa worktree, o gitleaks varre o histórico pelo repositório
  principal (`--log-opts=--all`); antes, ele não via o histórico.

## v0.16.0

Rodada nova num projeto que já tem pasta de documentos (antes, cada sessão
improvisava uma subpasta para a fase nova, e a retomada e as ferramentas que
leem `.project/state.md` não achavam o estado):

- A rodada atual fica sempre na raiz de `.project/`. Ao começar outra mudança
  (estágio 11 da anterior marcado, ou o usuário diz que é outro pedido), a
  rodada anterior vai para `.project/<fase>/` com `git mv` e commit
  `scaffold(0): arquiva <fase>`. Rodada não terminada só é arquivada com a
  confirmação do usuário (`references/documentos.md`, "Rodada nova numa pasta
  que já tem documentos").
- `spec.md`, `design/` e `docs-sistema.yaml` ficam na raiz e evoluem com o
  sistema; o resto (estado, tickets, roteamento, testes, segurança,
  relatórios, `runs.log`, `model-log.md`) vai com a fase.
- `state.md` ganha `Fase:` e `Fases anteriores:`.
- `.gitignore` com `.project/**/security/raw/` (externo: `**/security/raw/`),
  para os relatórios brutos das fases arquivadas continuarem fora do git.
  Pastas com a entrada antiga são corrigidas antes de arquivar.

## v0.15.0

Ondas por script, não pelo modelo (numa execução real, as ondas do router
vieram com 60 dependências fora de ordem e 48 conflitos de arquivo num ciclo,
e com tickets inventados e duplicados em outro):

- Estágio 6 em dois passos: o `scaffold-router` só classifica (nível e motivo
  em `.project/classificacao.json`) e `scripts/ondas.py` monta o
  `agent-map.json`, no mesmo formato de antes. O script recusa id duplicado,
  dependência que não existe, ciclo, ticket sem classificação, inventado ou
  repetido, nível inválido e forte sem motivo, e não grava nada com erro.
  Ondas: `INFRA-000` sozinho na 1; cada ticket na primeira onda depois das
  dependências sem conflito de arquivo (diretório conflita com o que está
  dentro). Mesma entrada, mesmas ondas.
- O script roda com `python3`, `python`, `py -3` ou na imagem
  `python:3.12-slim` do estágio 9; sem nenhum, o orquestrador monta as ondas e
  confere por uma lista de verificação em `stages.md`, e avisa no plano.
- `model-log.md` com formato fixo (`model-routing.md`): tabelas "Estágio 6:
  correções do orquestrador", "Escaladas" e "Reexecuções", com níveis. Mudança
  de nível depois do router (inclusive pedido do usuário) passa a ser
  registrada.
- `tests/test_ondas.py` (`python -m unittest discover tests`).

## v0.14.0

Codex, Gemini CLI e Cursor, além do Claude Code (adaptadores novos, ainda sem
execução real nessas plataformas):

- Roteamento por nível: `leve`, `medio` e `forte` no lugar de haiku, sonnet e
  opus. `agent-map.json`, `runs.log` e `state.md` gravam o nível; nomes do
  Claude em extensões e arquivos antigos valem como nível.
- `references/plataformas.md`: por plataforma, o modelo de cada nível, como
  lançar subagente com modelo explícito, paralelismo, limite de turnos,
  comandos de sessão e pasta fora do projeto. `SKILL.md` e as referências não
  citam mais comandos do Claude Code fora dessa tabela; `state.md` ganha
  `Plataforma:` e, se o usuário trocar, `Modelos:`.
- `adapters/build.py` gera, a partir de `skills/` e `agents/`: subagentes do
  Codex em TOML, extensão do Gemini CLI (um subagente por nível, porque ele
  não escolhe modelo por chamada) e subagentes do Cursor (`model: inherit`),
  além de `.codex-plugin/` e `.cursor-plugin/`. `--check` acusa adaptador
  desatualizado.
- Sem nenhum `scaffold-*` disponível, o pipeline para antes do estágio 2 e
  pede a instalação dos agentes.

## v0.13.3

Worktree e branch do pipeline não ficam para trás (numa execução real
sobraram worktrees `worktree-agent-*` depois do merge):

- Estágio 7: com implementadores em worktree isolada, cada ticket mergeado tem
  a worktree e a branch removidas na hora; tentativa relançada ou descartada
  também. Sem `--force`; antes do commit da onda, `git worktree list` só com a
  pasta do projeto.
- Estágio 11: passo de limpeza antes do relatório; o que não está mergeado vai
  para as pendências e é mostrado ao usuário.

## v0.13.2

Coerência depois das mudanças da v0.10.2 à v0.13.1 (revisão de todos os
arquivos):

- Nenhum texto manda mais colar regras no prompt do implementador; as
  convenções saem de `convencoes:` no topo do `tickets.yaml` (o planner as
  escreve) para a seção "Todos" de `regras-implementacao.md`.
- O implementador lê as seções das camadas que os seus arquivos tocam (antes,
  `banco` e `interface` nunca eram lidas).
- Falha de testes ao fim da onda: o ticket que falhou é relançado pelo
  escalonamento; ticket de correção só para merge e falha que não é de um
  ticket só. Modelo e orçamento definidos para o ticket de correção.
- `END` do `runs.log` aceita estágio, como o `START`. Versões e destaque de
  retomada atualizados no README e no INSTALL.

## v0.13.1

Estágio 9 mais seguro para o código do cliente (comandos testados num projeto
de teste com segredo, SQL concatenado e dependência vulnerável):

- Imagens com versão fixa: gitleaks v8.30.1, semgrep 1.178.0, trivy 0.74.0.
- Projeto montado somente leitura (`:ro`) em todos os scanners.
- semgrep com `--metrics off` e regras fixas (`p/default`, `p/owasp-top-ten`,
  `p/secrets`): `--config auto` exige enviar métricas. Sem checagem de versão.
- pip-audit e bandit num container descartável com versões fixas, em vez de
  `pip install` no Python da máquina.

## v0.13

Menos tokens na sessão principal:

- Pontos de compactação sugerem `/clear` + `/molbytes:molbytes-scaffold
  continuar` (sessão recomeça leve pelo `state.md`); `/compact` fica como
  alternativa, porque relê a conversa inteira para resumi-la.
- Todos os subagentes gravam o trabalho em arquivo e respondem em até 10
  linhas. O reviewer grava o próprio `code-review-report.md` em vez de
  devolvê-lo inteiro.
- Regras do implementador gravadas uma vez em `.project/regras-implementacao.md`
  (convenções e regras por área, inclusive de extensões); as regras de código
  seguro passaram para o próprio agente. O prompt de cada implementador fica
  só com o ticket, o arquivo de regras e o modelo.
- `runs.log` registra os tokens de cada subagente no `END`, e o
  `pipeline-report.md` mostra tokens por estágio.

## v0.12

- Ticket de correção (`FIX-...`, `SECURITY-...`): todo implementador lançado
  fora do estágio 7 (plano de teste, segurança, review, merge, estágio 11)
  recebe um ticket com arquivos permitidos, teste e critério.
- Estágio 11: testes no `scaffold-tester` e rescan no `scaffold-security`; a
  sessão principal só faz o gate e o relatório. Orçamentos no watchdog.
- Escalonamento único: falha de teste repete no mesmo modelo e depois sobe um
  nível; `TRAVADO:` sobe direto. Correção do plano usa o modelo mais alto dos
  tickets de origem.
- Implementadores do estágio 7 em segundo plano, para o `status` responder
  durante a onda.
- Triagem de segurança: baixa e falso positivo ficam em `findings.yaml`; o
  orquestrador os copia para `tech_debt` (agora com `origem` e
  `preexistente`).
- Índice de tickets com `security_reqs`, `criterios_aceite` e `testes` iguais
  no planner e em `stages.md`.
- Modo alteração: estágio 3 só com o que a mudança traz; propõe pular o design
  quando não há tela nova.
- Capa sem número de versão; README e INSTALL com o estado atual e esforço
  médio na sessão principal.

## v0.11

- Contrato das extensões (`references/extensoes.md`, contrato 1): quando e
  como carregar (depois da pasta de documentos e do modo; várias em ordem
  alfabética), a linha `Contrato: extensões 1` que a extensão declara, o que
  ela pode acrescentar (perguntas no grill-me dentro do limite, arquivos na
  pasta de documentos, pausas, roteamento calibrado com motivo explícito,
  condições no gate) e o que não pode mudar (estágios, pausas, gate,
  formatos de arquivo, flags). Conflito: o pipeline prevalece.

## v0.10.2

- Retomada numa sessão nova: `/molbytes:molbytes-scaffold continuar` (só
  `continuar` não carrega a skill numa sessão nova).
- `state.md` registra `Flags:` e `Extensão:`; depois de uma compactação o
  orquestrador reaplica as flags e invoca a extensão de novo.
- `--sem-design`: planner, tester e plano de teste usam a spec quando não há
  `.project/design/`. `--ate` aceita número ou nome do estágio.
- Estágio 9: comandos em bash (a ferramenta do Claude Code), relatórios brutos
  na pasta de documentos (no modo externo, nada é criado no projeto do
  cliente) e varreduras sem `.project/`.
- README: exemplos de execução (projeto novo, alteração, `--ate`,
  `--sem-design`, retomada), tabela de flags e comandos durante o pipeline.

## v0.10.1

- O orquestrador sugere também esforço médio para a sessão principal e não
  invoca skills de processo de outros plugins durante o pipeline.
- INSTALL: seção "Custo" (sonnet com esforço médio, uma sessão por ciclo,
  desligar plugins de processo como `superpowers` no projeto do pipeline).

## v0.10

Menos gasto de tokens, a partir de uma execução real (sessão principal em opus
gastou mais que todos os subagentes; 77% dos tickets em opus; implementadores
lendo spec e tickets inteiros):

- Seção "Custo" no orquestrador: sugere `/model sonnet` para a sessão
  principal, proíbe trabalho pesado nela (merge, depuração e correção vão para
  subagente), leitura só por trechos e saída de teste filtrada; compactação a
  cada onda do estágio 7.
- Tickets em dois níveis: índice curto `tickets.yaml` e um arquivo
  autossuficiente por ticket em `tickets/<id>.md` (até ~4 mil caracteres). O
  implementador lê só o dele; o router lê só o índice.
- Spec com até ~30 mil caracteres; ciclos acima de ~30 tickets são divididos.
- Roteamento: opus só com motivo de uma lista fechada; na dúvida, sonnet;
  acima de 25% em opus, o plano do estágio 6 mostra a lista com os motivos.

## v0.9

- Plano de teste no estágio 8: `plano-de-teste.yaml` liga cada item a um
  critério de aceite, fluxo, risco ou requisito de segurança; os testes são
  executados e cada item marcado (`passou`, `falhou`, `bloqueado`, `manual`).
  Falhas são corrigidas automaticamente no código (no máximo 2 tentativas por
  item; depois a skill pergunta), sem afrouxar o teste. O estágio 11 roda o
  plano de novo e o gate exige os itens automatizados passando ou aceitos;
  testes manuais vão como lista no relatório. Ver `references/plano-de-teste.md`.

## v0.8

- Alteração de sistema existente: se o projeto já tem código, a skill pergunta
  se é projeto novo ou alteração. Na alteração, registra o ponto de partida
  (`base_commit` e testes que já falham, que não bloqueiam o gate) e procura a
  documentação do sistema no projeto; se não achar, pergunta se há em outro
  lugar. Sem documentação, só altera o sistema. Com documentação, ela é
  atualizada junto com o código (campo `docs` nos tickets), conferida no code
  review e exigida no gate do estágio 11. Detalhes em `references/alteracao.md`.

## v0.7

- Pasta de documentos: no início, a skill pergunta se os documentos ficam em
  `.project/` (padrão) ou numa pasta separada, com git próprio, para não sujar
  o projeto do cliente. O vínculo fica em `~/.molbytes/projetos.json`; se a
  pasta sumir, a skill diz onde procurou e pergunta onde estão os documentos.
  Subagentes recebem o caminho real. Detalhes em `references/documentos.md`.

## v0.6

- Extensões: antes do estágio 1 (e ao retomar), o orquestrador carrega uma
  skill `molbytes-extension` se houver uma instalada e segue a tabela dela
  sobre em que estágio entra cada referência. Permite templates por stack,
  domínio ou empresa sem alterar o pipeline.

## v0.5.2

- Agentes sem viés de PDV: o designer adapta o design ao produto e aos
  dispositivos da spec; o reviewer prioriza os riscos altos de `risks.yaml` em
  vez de uma ordem fixa (dinheiro, sync offline).
- `references/security.md`: superfícies de ataque, pagamentos e revisão manual
  passam a valer conforme o projeto ("se houver", "ex.:").
- INSTALL.md: seção "Recomendados (opcional)".

## v0.5.1

- Layout padrão de plugin: `skills/` e `agents/` na raiz do repositório. Com
  os caminhos personalizados em `.claude/`, o plugin carregava a skill mas não
  os 8 subagentes.

## v0.5

- Ticket `INFRA-000` obrigatório: estrutura, runner de testes, linter e todas as
  dependências antes da onda 1.
- Manifestos de dependência (`package.json`, lockfiles...) só em tickets de
  infra: acaba o conflito entre implementadores paralelos.
- Testes unitários sem banco, porta fixa ou serviço externo durante o estágio 7.
- Pausa para aprovação depois do estágio 6 (tickets por modelo, ondas, tempo
  estimado) antes do estágio 7, o mais caro.
- `.project/security/raw/` fora do git (o relatório do gitleaks contém os
  segredos achados); `findings.yaml` nunca guarda o valor do segredo.
- O orquestrador cola as regras no prompt dos subagentes: funciona com a skill
  instalada no projeto ou em `~/.claude/`.
- Reexecução de ticket também apaga arquivos novos (`git clean`).
- Texto genérico ("o usuário"), sem nomes nem caminhos pessoais.
- Licença MIT.
- `/agents` saiu do Claude Code: verificação agora por `/plugin` e parada por `/tasks`.
- Distribuição como plugin do Claude Code (`/plugin install molbytes@molbytes`).

## v0.4 — segurança

- Modelo de ameaças e dados pessoais (LGPD/RGPD) já na spec; `security_requirements`
  testáveis viram critérios de aceite dos tickets.
- Regras de código seguro para todo implementador.
- Novo estágio 9: audit → triage → fix → verify, com o novo subagente
  `scaffold-security` (opus).
- Achado médio: o usuário decide corrigir ou aceitar o risco (fica registrado).
- Correção sempre começa por um teste que reproduz a falha; verificação feita
  por outro agente; no máximo 2 tentativas por achado.
- Estágio 11: testes finais + rescan rápido + gate (não termina com crítico ou
  alto aberto).

## v0.3

- `maxTurns` em todos os subagentes: o Claude Code encerra quem passar do limite.
- Orçamento de tempo por ticket/estágio, registrado em `.project/runs.log`.
- Aviso quando um subagente passa de 2x o tempo esperado.
- Comando `status` para ver o que está rodando e há quanto tempo.
- Para ver ou parar um subagente: `/agents` (aba Running) ou `/tasks`.
- Reexecução automática um nível de modelo acima quando um agente trava.

## v0.2

- `.project/state.md`: checkpoint atualizado a cada estágio.
- Pontos de compactação sugeridos nos estágios 2, 5 e 7.
- Retomada por `continuar` após /compact ou em sessão nova.
- Recomendação de `/autocompact 500k`.
