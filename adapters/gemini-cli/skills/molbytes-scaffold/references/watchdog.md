# Watchdog de subagentes

Objetivo: detectar subagente que já deveria ter terminado e continua rodando,
sem gastar tokens vigiando.

## Camada 1 — limite duro (a plataforma aplica, quando tem)

Onde a plataforma permite, cada subagente tem um limite de turnos na
definição dele (`maxTurns` no Claude Code; equivalentes em
`references/plataformas.md`). Ao atingir o limite, a plataforma encerra o
subagente. Sem esse limite na plataforma, a camada 2 é a única proteção. Trate como **parcial** qualquer retorno que não
traga o resumo final pedido (arquivos alterados, comando e resultado dos
testes), mesmo que não venha marcado como tal.

| Subagente | limite de turnos |
|---|---|
| scaffold-router | 10 |
| scaffold-planner | 30 |
| scaffold-designer | 30 |
| scaffold-architect | 40 |
| scaffold-reviewer | 40 |
| scaffold-tester | 50 |
| scaffold-security | 50 |
| scaffold-implementer | 60 |

Valores iniciais. Ajuste com base em `.project/runs.log`.

## Camada 2 — orçamento de tempo (o orquestrador verifica)

O `.project/runs.log` é escrito por `scripts/runlog.py` (na pasta desta skill,
ao lado de `references/`; rode como o `ondas.py` do estágio 6), nunca à mão.
Ao lançar cada subagente:

    python <skill>/scripts/runlog.py <documentos> start <agente> <ticket ou estágio> <nível>/<modelo> <orçamento min> [--id <id>]

Ao receber o resultado:

    python <skill>/scripts/runlog.py <documentos> end <agente> <ticket ou estágio> ok|parcial|travado|falhou --id <id> --tokens <N> [--turnos <N>] [--nota "<texto>"] [--duracao-ms <N>]
    (sem total na plataforma: --sem-tokens no lugar de --tokens <N>)

Quando o total chega depois do END gravado com `--sem-tokens`:

    python <skill>/scripts/runlog.py <documentos> tokens --id <id> <N>

O script grava:

    <inicio ISO> | START | <agente> | <ticket ou estágio> | <nível>/<modelo> | orçamento <min> | tentativa <id>
    <fim ISO> | END | <agente> | <ticket ou estágio> | ok|parcial|travado|falhou | <min reais> | <tokens> tokens | <nota> | tentativa <id>

Se o START não receber `--id`, ele gera um. Associe o ID à execução da
plataforma e passe-o no END. Cada reexecução ganha outro ID, mesmo com o
mesmo agente e ticket. `runlog.py <documentos> abertos` mostra as tentativas
ativas na retomada. O END sem ID só fecha um par agente/ticket quando há um
único START aberto para ele. Linhas antigas seguem legíveis.

A hora vem do relógio e os minutos são o fim menos o início da tentativa
identificada; o status só aceita os quatro da lista. Turnos, motivo do
parcial e o que mais precisar ir junto vão em `--nota`, nunca no status nem nos
minutos: numa execução real, a coluna de minutos passou a receber turnos, o
status ganhou frases e linhas perderam a data, e o `status` e a calibração do
roteamento passaram a contar errado. Sem START aberto, o script não grava e
diz por quê: grave o START que faltou antes.

`--tokens` é o total que a plataforma mostra no resultado do subagente (ou no
aviso de término, em segundo plano). O script não grava o END sem ele; só
quando a plataforma não mostra total nenhum, passe `--sem-tokens`, e ele grava
`?`. Se o total chegar depois (em segundo plano, o relatório pode vir antes
do aviso de término), `runlog.py tokens --id <id> <N>` troca o `?` desse END
pelo número; ele recusa END que já tem número. Numa execução real, um terço
dos END saiu com `?`. É o dado que
permite calibrar o roteamento por custo, não só por tempo. Grave o END de cada
subagente assim que o resultado ou o aviso dele chegar, antes de tratar o
próximo: numa execução real, os ENDs gravados em lote no fim da onda saíram
com `?` em 36 de 45 linhas, porque o total já não estava à mão.

`--duracao-ms` é a duração que a plataforma mediu, quando o aviso de término
traz uma (`durationMs` no Claude Code). Passe sempre que houver: os minutos
saem dela, não do relógio, e um END gravado tarde fica com o tempo real do
agente e a nota "END gravado N min depois do fim". Numa execução real, um
END gravado na manhã seguinte registrou mais de 13 horas para um agente que
levou 13 minutos.

**O relatório entregue é o resultado.** Quando o relatório do subagente
chega, grave o END e siga, mesmo que a plataforma diga que ele ainda espera
trabalho próprio em segundo plano (no Claude Code: *waiting on its own
background work*). Essa sobra é conferida na mesma hora: o processo ainda
existe? O arquivo de saída que ele citou ganhou linha nova? Se o relatório
depende dela (testes que não correram), o resultado é **parcial**; nunca
deixe o próximo passo esperando por ela. Essa sobra pode não avisar nunca:
numa execução real, o orquestrador encerrou o turno "esperando o processo em
segundo plano" de um agente que já tinha entregado, nenhum aviso chegou e a
rodada ficou parada a noite inteira até o usuário perguntar.

**Sem chamada só para o runlog.** Cada chamada do orquestrador relê o
contexto inteiro da sessão. O START vai na mesma mensagem que lança o
subagente (as duas chamadas juntas); o END vai na mesma mensagem da ação
seguinte, ou no mesmo comando de shell (`runlog.py ... end ... && runlog.py
... start ...` quando um ticket termina e o próximo começa). Numa execução
real, as chamadas que só gravavam o runlog eram um décimo do custo da sessão.

**Sem Python nem Docker:** escreva as mesmas linhas à mão, com `date` no shell.
Escolha um ID único por tentativa e use o mesmo no START e END; os minutos são
o fim menos o início, contados no relógio.

Orçamento esperado (minutos):

| Tipo | leve | medio | forte |
|---|---|---|---|
| ticket complexidade baixa | 5 | 8 | 10 |
| ticket complexidade média | — | 15 | 20 |
| ticket complexidade alta | — | 25 | 30 |
| estágios 2-6 | 5 | 15 | 20 |
| sondagem das premissas (estágio 3) | — | 20 | — |
| mapa do código: gerar | — | 20 | — |
| mapa do código: atualizar | — | 10 | — |
| estágio 8 | — | 25 | 30 |
| 9.1 audit (ferramentas + revisão) | — | — | 40 |
| 9.3 fix por ticket | — | — | 20 |
| 9.4 verify por ticket | — | — | 15 |
| ticket de correção (FIX-...) | — | 15 | 20 |
| reconhecimento (architect, só leitura) | — | 15 | — |
| estágio 10 | — | 25 | 30 |
| 10 impacto fora do diff | — | 20 | 25 |
| 11 testes | — | 20 | — |
| 11 rescan | — | 15 | 20 |

**Quando verificar** (nunca em loop, nunca com `sleep`):
- quando qualquer subagente da onda termina;
- ao fim de cada onda do estágio 7;
- antes de encerrar o turno com START aberto;
- quando o usuário digitar `status` (ou um plugin o rodar por ele, quando um
  START aberto passa de 2x o orçamento: vale a mesma verificação).

Não fique perguntando repetidamente se os subagentes terminaram: cada checagem
reenvia a conversa inteira e custa tokens. A plataforma avisa quando um
subagente em segundo plano termina (ou devolve o resultado, quando roda em
primeiro plano).

**Encerrar o turno esperando.** O turno só termina com START aberto se cada
um deles for um subagente que ainda trabalha e que a plataforma vai avisar ao
terminar. Antes de encerrar, rode `runlog.py <documentos> abertos` e confira
cada tentativa: a que já entregou relatório ganha o END agora; a que passou de
2x o orçamento recebe o aviso abaixo agora, sem esperar outro gatilho. Com o
último subagente da onda aberto, nenhum dos gatilhos acima volta a acontecer
sozinho. Na mensagem final do turno, diga quais tentativas seguem abertas e
até quando cada uma deveria terminar (início + 2x o orçamento), para o
usuário saber quando estranhar e digitar `status`.

Em cada verificação, para cada START sem END, calcule o tempo decorrido:
- acima de **1,5x** o orçamento: marque como "lento" no `status`;
- acima de **2x**: avise o usuário:

  > ⚠️ `BE-004` (scaffold-implementer, medio) está rodando há 34 min;
  > o esperado era 15. Veja no painel de tarefas (`/tasks` no Claude Code;
  > nas outras plataformas, ver `plataformas.md`).
  > Se estiver repetindo a mesma coisa, pare ele por lá e me diga `parei BE-004`.

O orquestrador não força a parada de um subagente: quem para é o usuário, pelo
painel de tarefas da plataforma. Os outros subagentes da onda continuam.

**"Aguardando" não é estado:** um subagente que diz esperar trabalho em
segundo plano (suíte, repetição de teste) por mais de 2x o tempo esperado
pode estar preso num processo sem prazo. Confira o processo e os arquivos de
log ou resumo que ele citou antes de marcá-lo como aguardando; parado ou sem
saída nova, avise o usuário como acima. Numa execução real, uma repetição sem
prazo ficou parada por quase duas horas e só foi vista porque o usuário
perguntou. Se o subagente já entregou o relatório, ele não está aguardando:
vale "O relatório entregue é o resultado", acima.

## Tratamento do resultado

| Resultado | Ação |
|---|---|
| ok | segue normal |
| parcial (bateu o limite de turnos) | ver `git diff` dos arquivos do ticket; se avançou, continuar **uma vez** de onde parou; se não avançou, tratar como travado |
| `TRAVADO:` (o próprio agente desistiu) ou parado pelo usuário | reexecutar uma vez com o modelo um nível acima (leve→medio→forte), com o erro relatado no prompt |
| falhou de novo em forte | no Claude Code, perguntar se tenta com Fable (`model-routing.md`, "Fable"); sem o sim, parar o ticket, marcar em `state.md` > Pendências, seguir com os tickets que não dependem dele, e avisar o usuário |

Antes de reexecutar um ticket, descarte alterações parciais dos arquivos dele
para não misturar duas tentativas. `git checkout` sozinho não apaga arquivos
novos, então use os dois:

    git checkout -- <arquivos>
    git clean -fd -- <arquivos>

Confira antes com `git status -- <arquivos>` que só há arquivos do ticket.

Registre toda reexecução em `.project/model-log.md` (tabela "Reexecuções" e,
se o nível subiu, "Escaladas"; formato em `model-routing.md`).

## Comando `status`

Quando o usuário digitar `status`, responda com uma tabela curta:

| Ticket | Agente | Nível/modelo | Rodando há | Orçamento | Situação |
|---|---|---|---|---|---|

seguida do estágio/onda atual. Os que rodam saem de
`python <skill>/scripts/runlog.py <documentos> abertos` (ticket, agente,
nível, minutos rodando e orçamento).
