# Plataformas

O pipeline é o mesmo em todas as plataformas. Muda só o mecanismo: como lançar
um subagente com o modelo certo, se ele roda em paralelo, como recomeçar a
sessão. Leia só a seção da sua plataforma. Se não souber em qual está,
pergunte ao usuário.

## Níveis de modelo

| Nível | Claude Code | Codex | Gemini CLI | Cursor |
|---|---|---|---|---|
| `leve` | `haiku` | `gpt-6-luna` | `flash-lite` | o menor da família em uso (ex.: Claude Haiku, GPT Luna) |
| `medio` | `sonnet` | `gpt-6.1-sol` | `flash` | o intermediário (ex.: Claude Sonnet, GPT Sol) |
| `forte` | `opus` | `gpt-6-astra` | `pro` | o mais forte (ex.: Claude Opus, GPT Astra) |

Nomes de modelo mudam com frequência. Se a plataforma recusar um nome, ou se
o usuário preferir outros, pergunte uma vez quais modelos usar em cada nível
e grave em `state.md` (`Modelos: leve=..., medio=..., forte=...`). Essa linha,
quando existe, vale mais que a tabela.

## Claude Code

- **Lançar:** ferramenta Agent, `subagent_type` = `scaffold-*` (com ou sem o
  prefixo `molbytes:`), parâmetro `model` = `haiku`, `sonnet` ou `opus`.
  O nome curto usa a versão mais nova; variável `ANTHROPIC_DEFAULT_*_MODEL`
  definida na máquina fixa outra: avise o usuário. `fable` só com o sim dele
  (`model-routing.md`, "Fable").
- **Paralelo:** várias chamadas na mesma mensagem; no estágio 7, com
  `run_in_background: true`. O aviso de término chega sozinho.
- **Tokens:** o resultado do subagente (ou o aviso de término, em segundo
  plano) traz o uso dele, com `total_tokens`; é esse número que vai no END do
  `runs.log`. Em segundo plano, o relatório do subagente pode chegar antes do
  aviso de término, que é onde vem o total (`subagent_tokens`): grave o END
  quando chegar o relatório (com `--sem-tokens` se ainda não houver total) e
  complete com `runlog.py tokens --id <id> <N>` quando o aviso chegar.
- **Limite de turnos:** `maxTurns` no frontmatter de cada agente (já vem
  definido).
- **Tarefas em execução:** `/tasks`.
- **Notificação push:** ferramenta `PushNotification`, quando a sessão a
  tiver (app desktop ou celular conectado).
- **Comandos:** sessão limpa `/clear`; compactar `/compact`; modelo
  `/model sonnet`; retomar `/molbytes:molbytes-scaffold continuar` (cópia
  manual: `/molbytes-scaffold continuar`).
- **Compactação automática:** com janela de 1M de tokens, ela só começa perto
  do fim, e cada turno relê a conversa inteira até lá. `"autoCompactWindow":
  400000` em `~/.claude/settings.json` (de 100000 a 1000000) a faz começar
  antes.
- **Pasta fora do projeto:** `permissions.additionalDirectories` em
  `~/.claude/settings.json`, ou `/add-dir <pasta>` na sessão.

## Codex

- **Versão mais nova:** os nomes da tabela têm número e envelhecem. No início da
  rodada, se o ambiente expuser a lista de modelos, compare: havendo versão mais
  nova da mesma família, use-a, grave em `Modelos:` do `state.md` e diga em uma
  linha. Sem lista, fique com a tabela; nunca invente um nome.
- **Verificar o modelo:** se o ambiente expuser os modelos aceitos pela
  ferramenta de delegação, passe essa lista em `--disponiveis` (IDs separados
  por vírgula). Se faltar algum modelo usado no lote, peça substitutos e grave o mapa em
  `state.md`. Sem lista, a disponibilidade fica não verificada: faça o
  lançamento com modelo explícito e, se o Codex o recusar, pare e peça um
  substituto. Use o Python local na preparação do lançamento:

  ```powershell
  python <skill>/scripts/verificar-modelo-codex.py --agente scaffold-planner --nivel medio --estagio 5 --tarefa "estágio 5: tickets"
  ```

  Se `state.md` trouxer modelos alternativos, acrescente
  `--modelos "leve=...,medio=...,forte=..."`. O estágio 9 exige forte;
  use `--minimo` para os demais pisos específicos de `model-routing.md`.
  Para a onda inteira, passe uma lista JSON com `--lote -` pela entrada
  padrão (ou indique um arquivo), com `tarefa`, `agente`, `nivel`, `estagio`,
  `motivo` e, quando aplicável, `minimo` por tarefa. Um erro no lote
  bloqueia todo o lançamento. Use a mesma saída para a linha de status, o
  modelo explícito na delegação e o campo `nível/modelo` do START em
  `runs.log`; agrupe os STARTs com as demais operações de lançamento.
- **Lançar:** peça ao Codex um subagente pelo nome (`scaffold-architect`
  etc.) e informe o modelo validado ao lançar. Use `fork_turns="none"` quando
  a API do Codex exigir isso para aceitar um modelo explícito; nesse caso, o
  prompt leva todo o contexto necessário para a tarefa. As definições do molbytes
  (`.codex/agents/` ou `~/.codex/agents/`) não fixam modelo, então vale o que
  você passar; sem modelo, o Codex usa `[agents] default_subagent_model` ou o
  modelo da sessão, o que este pipeline não permite.
- **Paralelo:** subagentes lançados juntos rodam em paralelo, e o Codex espera
  todos terminarem antes de responder. Não há segundo plano: `status` e o
  watchdog (camada 2) rodam ao fim de cada onda. O limite de execuções
  simultâneas é `[agents] max_concurrent_threads_per_session`; se a onda for
  maior, lance em lotes.
- **Limite de turnos:** não há. Só o orçamento de tempo do `runs.log` protege
  contra subagente travado.
- **Comandos:** sessão limpa `/new`; compactar `/compact`; modelo `/model`;
  retomar `$molbytes-scaffold continuar`.
- **Pasta fora do projeto:** o sandbox só grava na pasta do projeto. Abra o
  Codex com `--add-dir <pasta>` ou acrescente a pasta em
  `[sandbox_workspace_write] writable_roots` do `~/.codex/config.toml`.
- **Docker (estágio 9):** o sandbox pode bloquear o `docker`. O Codex pede
  aprovação para rodar fora dele: avise o usuário que é esperado.
- **Windows:** o shell é PowerShell; rode os comandos bash de `security.md`
  com `bash -c` (Git Bash).

## Gemini CLI

O Google está trocando o Gemini CLI pelo Antigravity CLI (desde junho de 2026
o Gemini CLI só atende chave de API paga e Code Assist Standard/Enterprise).
O Antigravity importa esta extensão com `agy plugin import gemini`.

- **Agentes por nível:** o Gemini CLI não escolhe modelo por chamada, então a
  extensão traz um agente por nível: `<nome>-<nível>` (ex.:
  `scaffold-implementer-forte`, `scaffold-router-leve`). Para lançar
  `scaffold-implementer` no nível forte, chame `scaffold-implementer-forte`.
  Existem: `scaffold-architect-forte|medio`, `scaffold-designer-medio`,
  `scaffold-planner-medio`, `scaffold-router-leve`,
  `scaffold-implementer-leve|medio|forte`, `scaffold-tester-medio`,
  `scaffold-security-forte|medio`, `scaffold-reviewer-forte|medio`. Nível
  sem agente: use o mais próximo acima e diga ao usuário em uma linha.
- **Lançar:** cada agente é uma ferramenta; chame pelo nome com o prompt.
- **Paralelo:** se várias chamadas no mesmo turno não rodarem em paralelo,
  rode os tickets da onda um por vez (a ordem dentro da onda não importa).
- **Limite de turnos:** `max_turns` e `timeout_mins` na definição de cada
  agente (já vêm definidos).
- **Comandos:** sessão limpa `/clear`; compactar `/compress`; modelo
  `/model set flash`; retomar `/molbytes-scaffold continuar`.
- **Pasta fora do projeto:** `/directory add <pasta>` na sessão, ou abra o
  Gemini CLI com `--include-directories <pasta>`.

## Cursor

- **Lançar:** subagente pelo nome (`scaffold-architect` etc.), informando o
  modelo do nível ao lançar. As definições do molbytes para o Cursor usam
  `model: inherit`, então sem modelo explícito o subagente herda o da sessão,
  o que este pipeline não permite.
- **Paralelo:** várias chamadas na mesma mensagem; no estágio 7, em segundo
  plano quando disponível.
- **Limite de turnos:** não há. Só o orçamento de tempo do `runs.log`.
- **Comandos:** sessão limpa: novo chat (CLI: `/clear`); compactar
  `/summarize`; modelo: seletor de modelo (CLI: `/model`); retomar
  `/molbytes-scaffold continuar`.
- **Pasta fora do projeto:** acrescente a pasta ao workspace.

## Sem subagentes

Se a plataforma não mostrar nenhum agente `scaffold-*`, pare antes do estágio
2 e diga ao usuário para instalar os agentes conforme o INSTALL.md da
plataforma. Não rode os estágios na sessão principal: o roteamento de modelo,
o paralelismo e a separação entre quem corrige e quem verifica dependem dos
subagentes.
