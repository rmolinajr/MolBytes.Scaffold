# MolBytes.Scaffold

[English](README.md) · **Português (Brasil)**

Skill para o [Claude Code](https://claude.com/claude-code), o Codex, o Gemini
CLI e o Cursor que leva um projeto de software da ideia ao código testado,
auditado e revisado, em 11 estágios.

## Uso rápido

Guias de instalação e primeiro comando por plataforma

[Claude Code](INSTALL.pt-BR.md#claude-code) · [Codex](INSTALL.pt-BR.md#codex) · [Gemini CLI](INSTALL.pt-BR.md#gemini-cli) · [Cursor](INSTALL.pt-BR.md#cursor)

No Claude Code, instale o plugin.

    /plugin marketplace add rmolinajr/MolBytes.Scaffold
    /plugin install molbytes@molbytes

Abra a pasta do projeto no Claude Code e rode o comando.

    /molbytes:molbytes-scaffold Agenda para clínicas

## Pipeline

O fluxo passa por entrevista, especificação, implementação, testes, segurança e revisão.

Uma sessão principal atua como **orquestrador**: conversa com você, delega cada
estágio a um subagente especializado com o nível de modelo certo (leve, médio
ou forte; no Claude Code, haiku, sonnet ou opus),
confere o resultado e faz commit. Ela mesma não escreve código de produção.

> **Idioma:** palavras e flags digitadas valem em português ou inglês
> (`continuar` ou `continue`, `--ate` ou `--until`), e a descrição do projeto
> também. O comando com barra tem um nome só, em inglês. As instruções da skill
> e os arquivos que ela cria são em português.

<details>
<summary>Ver os 11 estágios, entregáveis e aprovações</summary>

| # | Estágio | Subagente | Saída | Pausa para você |
|---|---------|-----------|-------|-----------------|
| 1 | grill-me | sessão principal | `.project/qa.json` | conversa |
| 2 | spec + modelo de ameaças | `scaffold-architect` | `.project/spec.md` | **aprovar spec** |
| 3 | riscos, dívida técnica, requisitos de segurança | `scaffold-architect` | `.project/risks.yaml` | — |
| 4 | design | `scaffold-designer` | `.project/design/` | — |
| 5 | tickets | `scaffold-planner` | `.project/tickets.yaml` | — |
| 6 | roteamento de modelos e ondas | `scaffold-router` + `scripts/ondas.py` | `.project/agent-map.json` | **aprovar plano e custo** |
| 7 | implementação paralela por ondas | `scaffold-implementer` | código | — |
| 8 | plano de teste → executar → corrigir falhas | `scaffold-tester` + `scaffold-implementer` | `.project/plano-de-teste.yaml` + testes | se a correção falhar 2x |
| 9 | segurança: audit → triage → fix → verify | `scaffold-security` + `scaffold-implementer` | `.project/security/` | só se sobrar decisão |
| 10 | code review (+ impacto fora do diff, na alteração) | `scaffold-reviewer` | `.project/code-review-report.md` (+ `impacto.md`) | só se sobrar decisão |
| 11 | testes finais + rescan + gate | `scaffold-tester` + `scaffold-security` | `.project/pipeline-report.md` | se bloquear |

</details>

## Exemplos e comandos

### Exemplos

Projeto novo, do grill-me ao gate:

```
/molbytes:molbytes-scaffold Agenda para clínicas: agendamento online, lembrete por WhatsApp, painel do médico
```

Alterar um sistema que já existe (abra o Claude Code na pasta dele; `Alteração:` e `Change:` valem igual):

```
/molbytes:molbytes-scaffold Alteração: aceitar PIX no checkout
```

Só até os tickets, para revisar o plano antes de gastar com implementação:

```
/molbytes:molbytes-scaffold Agenda para clínicas: agendamento online e lembretes --ate tickets
```

API sem interface, pulando o design e com o roteamento econômico:

```
/molbytes:molbytes-scaffold API de cotação de frete para lojas virtuais --sem-design --economico
```

Retomar em outro dia, numa sessão nova:

```
/molbytes:molbytes-scaffold continuar
```

### Flags

| Flag | O que faz |
|---|---|
| `--ate <estágio>` ou `--until` | Para depois do estágio indicado, pelo número ou pelo nome (`--ate 5`, `--ate tickets`). |
| `--sem-design` ou `--no-design` | Pula o estágio 4; tickets e testes usam a spec no lugar do design. |
| `--economico` ou `--economy` | Usa a coluna "econômico" do roteamento de modelos. |
| `--pequeno` ou `--small` | Alteração pequena (até 3 tickets) num sistema existente: menos perguntas, spec curta, sem design nem pausa de custo. Testes, segurança, code review, impacto e gate continuam iguais. |

### Durante o pipeline

Digite na conversa:

| Comando | O que faz |
|---|---|
| `status` | Tabela dos subagentes rodando (ticket, modelo, tempo, orçamento) e o estágio ou a onda atual. |
| `continuar` ou `continue` | Depois de `/compact`: relê o `state.md` e segue do próximo passo. Depois de `/clear` (mais barato), use `/molbytes:molbytes-scaffold continuar`. |
| `aprovado` ou `approved`, ou o que mudar | Resposta às pausas: spec (estágio 2) e plano e custo (6). Defeito achado nos estágios 8 a 11 é corrigido sem perguntar; a pergunta só vem quando a correção depende de uma decisão sua. |

Recomendados do Claude Code: `/model sonnet` na sessão principal (os
estágios pesados já usam opus nos subagentes) e, nos pontos que a skill avisa
(fim dos estágios 2, 5, 8 e 9 e de cada onda do 7), `/clear` seguido de
`/molbytes:molbytes-scaffold continuar`: a sessão recomeça leve, pelo
`state.md`. `/compact` também serve, mas custa mais.

## Destaques

<details>
<summary>Ver os recursos e as salvaguardas do pipeline</summary>

- **Retomável:** `state.md` + git são a fonte da verdade. Nos pontos de
  pausa, `/clear` e `/molbytes:molbytes-scaffold continuar` (o mesmo comando
  serve numa sessão nova); depois de `/compact`, só `continuar`.
- **Extensível:** uma skill de extensão acrescenta regras por stack, domínio
  ou compliance sem mudar o pipeline; o contrato está em
  `references/extensoes.md`.
- **Alteração de sistema existente:** a skill procura a documentação do
  sistema (no projeto ou fora) e a atualiza junto com o código; sem
  documentação, só altera o sistema. Mudança pequena sai mais barata: riscos
  só do que muda e design pulado quando não há tela nova.
- **Mapa do código:** `.project/mapa-codigo.md` diz onde fica cada coisa
  (estrutura, pontos de entrada, módulos, contratos, comandos), com o commit
  que descreve. É atualizado pelo diff e conferido no gate: a rodada nova
  parte do mapa em vez de redescobrir o código.
- **Histórico das rodadas:** `.project/historico.md` guarda uma entrada curta
  por rodada (pedido, commits, áreas, decisões, o que ficou de fora) e as
  mudanças feitas fora do pipeline: "quando e por que isso mudou?" tem
  resposta sem abrir fase por fase.
- **Impacto fora do diff:** na alteração, uma segunda revisão lê o diff da
  rodada inteira procurando o que ele quebra fora de si (procedures, jobs,
  configuração, outros sistemas, dados antigos). Cada risco diz o fato que
  torna a mudança segura, conferido ou não, e se é difícil de desfazer. Bug
  real ou risco alto não provado é corrigido, ou aceito por você, antes do
  gate.
- **Testes travados por commit:** depois que o estágio 8 escreve os testes,
  os arquivos e o commit ficam registrados. Depois de cada correção o
  orquestrador confere o diff deles; teste mudado vai para você (aceitar ou
  desfazer), e o gate exige o diff vazio.
- **A entrevista confirma o que já sabe:** decisão que o `CLAUDE.md` do
  projeto, o histórico ou o mapa já respondem vira confirmação com a fonte, e
  o histórico conta perguntas feitas e confirmadas.
- **Documentos fora do projeto, se quiser:** spec, design e relatórios ficam em
  `.project/` ou numa pasta separada com git próprio, para não sujar o projeto
  do cliente. Ver [INSTALL.pt-BR.md](INSTALL.pt-BR.md#onde-ficam-os-documentos).
- **Paralelismo sem conflito:** tickets da mesma onda nunca tocam os mesmos
  arquivos; um ticket `INFRA-000` prepara estrutura, testes e dependências antes
  de tudo. As ondas saem de um script (`scripts/ondas.py`), não do modelo: ele
  confere dependências, conflitos de arquivo e tickets faltando ou inventados.
- **Roteamento de modelo por ticket:** pagamentos, auth, sync offline e
  concorrência vão para o nível forte; config e CRUD trivial para o leve; o
  resto para o médio. Cada plataforma traduz o nível para um modelo dela.
  Quando os testes falham, tenta de novo no mesmo modelo e depois sobe um
  nível.
- **Segurança em duas pontas:** modelo de ameaças e requisitos testáveis antes
  do código; gitleaks, semgrep e trivy (via Docker) + revisão OWASP depois. Toda
  correção começa por um teste que reproduz a falha e é verificada por outro
  agente.
- **Watchdog:** limite de turnos por subagente (onde a plataforma tem), orçamento de tempo em
  `.project/runs.log`, comando `status` a qualquer momento (os
  implementadores rodam em segundo plano).
- **Sessão principal leve:** ela só orquestra. Toda correção (teste,
  segurança, review, merge) vai para um implementador com um ticket de
  correção, e os testes e o rescan do estágio 11 rodam em subagentes.
- **Plano de teste com correção:** cada requisito vira item de um plano de
  teste; o que falha é corrigido no código (sem afrouxar o teste) e testado de
  novo; testes manuais vão como lista no relatório.
- **Sem números inventados:** relatórios só com o que testes e ferramentas
  mostraram.

</details>

## Estrutura

| Caminho | Conteúdo |
|---|---|
| [Skill](skills/molbytes-scaffold/SKILL.md) | Instruções do orquestrador. |
| [Estágios](skills/molbytes-scaffold/references/stages.md) e [referências](skills/molbytes-scaffold/references/) | Fluxo, roteamento, estado, testes, segurança e extensões. |
| [Scripts](skills/molbytes-scaffold/scripts/) | Ferramentas de ondas, retomada, registros e arquivamento. |
| [Agentes](agents/) | Definições de origem dos oito subagentes. |
| [Testes](tests/) e [CI](.github/workflows/check.yml) | Verificação dos scripts e dos adaptadores. |
| [Manifesto Claude Code](.claude-plugin/plugin.json) | Versão, autoria e metadados de origem. |
| [Adaptadores](adapters/) | Saídas geradas para [Codex](adapters/codex/), [Gemini CLI](adapters/gemini-cli/) e [Cursor](adapters/cursor/). |

Edite as fontes em skills, agents e no manifesto Claude Code. Em seguida,
rode [o gerador](adapters/build.py) e confira as saídas.

    python adapters/build.py
    python adapters/build.py --check

## Status

A versão atual é a v0.42.0. O pipeline tem histórico de uso em projetos reais
no Claude Code. O CI verifica os scripts e a geração dos adaptadores. Veja
os [guias por plataforma](INSTALL.pt-BR.md), as
[salvaguardas](SALVAGUARDAS.md) e o [histórico de versões](CHANGELOG.md).
Antes de processar pagamentos reais, planeje um pentest profissional.

## Autor

Criado por **Roberto Molina**, fundador da **MolBytes**.

- Site: [www.molbytes.io](https://www.molbytes.io)
- Página do projeto: [molbytes.io/projetos/molbytes-scaffold](https://www.molbytes.io/projetos/molbytes-scaffold)

## Suporte e contato

Dúvidas, sugestões ou uso em empresa: fale com a MolBytes pelo site
[www.molbytes.io](https://www.molbytes.io).

## Licença

[MIT](LICENSE) — livre para usar, modificar e distribuir, mantendo o aviso de
copyright da MolBytes.
