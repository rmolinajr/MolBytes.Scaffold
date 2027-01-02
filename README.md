# MolBytes.Scaffold

**English** · [Português (Brasil)](README.pt-BR.md)

A skill for [Claude Code](https://claude.com/claude-code), Codex, Gemini CLI
and Cursor that takes a software project from idea to tested, audited and
reviewed code, in 11 stages.

## Quick start

Installation and first command for each platform

[Claude Code](INSTALL.md#claude-code) · [Codex](INSTALL.md#codex) · [Gemini CLI](INSTALL.md#gemini-cli) · [Cursor](INSTALL.md#cursor)

Install the plugin in Claude Code.

    /plugin marketplace add rmolinajr/MolBytes.Scaffold
    /plugin install molbytes@molbytes

Open the project folder in Claude Code and run the command.

    /molbytes:molbytes-scaffold Clinic scheduling

## Pipeline

The workflow covers the interview, specification, implementation, tests, security and review.

A main session acts as the **orchestrator**: it talks to you, hands each stage
to a specialized subagent running at the right model tier (light, medium or
strong; in Claude Code, haiku, sonnet or opus), checks the result and commits.
It never writes production code itself.

> **Language:** typed words and flags work in English or Brazilian Portuguese
> (`continue` or `continuar`, `--until` or `--ate`), and you can describe your
> project in either. Slash commands have one name, in English. The skill's
> instructions and the files it creates are in Brazilian Portuguese.

<details>
<summary>See all 11 stages, deliverables and approvals</summary>

| # | Stage | Subagent | Output | Pauses for you |
|---|-------|----------|--------|----------------|
| 1 | grill-me | main session | `.project/qa.json` | conversation |
| 2 | spec + threat model | `scaffold-architect` | `.project/spec.md` | **approve spec** |
| 3 | risks, tech debt, security requirements | `scaffold-architect` | `.project/risks.yaml` | — |
| 4 | design | `scaffold-designer` | `.project/design/` | — |
| 5 | tickets | `scaffold-planner` | `.project/tickets.yaml` | — |
| 6 | model routing and waves | `scaffold-router` + `scripts/ondas.py` | `.project/agent-map.json` | **approve plan and cost** |
| 7 | parallel implementation in waves | `scaffold-implementer` | code | — |
| 8 | test plan → run → fix failures | `scaffold-tester` + `scaffold-implementer` | `.project/plano-de-teste.yaml` + tests | if a fix fails twice |
| 9 | security: audit → triage → fix → verify | `scaffold-security` + `scaffold-implementer` | `.project/security/` | only if a decision is left |
| 10 | code review (+ impact outside the diff, when changing a system) | `scaffold-reviewer` | `.project/code-review-report.md` (+ `impacto.md`) | only if a decision is left |
| 11 | final tests + rescan + gate | `scaffold-tester` + `scaffold-security` | `.project/pipeline-report.md` | if blocked |

</details>

## Examples and commands

### Examples

New project, from grill-me to the gate:

```
/molbytes:molbytes-scaffold Clinic scheduling: online booking, WhatsApp reminders, doctor dashboard
```

Change a system that already exists (open Claude Code in its folder; `Change:` and `Alteração:` work the same):

```
/molbytes:molbytes-scaffold Change: accept PIX at checkout
```

Only up to the tickets, to review the plan before spending on
implementation:

```
/molbytes:molbytes-scaffold Clinic scheduling: online booking and reminders --until tickets
```

API with no UI, skipping design and using economy routing:

```
/molbytes:molbytes-scaffold Shipping quote API for online stores --no-design --economy
```

Resume another day, in a new session:

```
/molbytes:molbytes-scaffold continue
```

### Flags

| Flag | What it does |
|---|---|
| `--until <stage>` or `--ate` | Stops after the given stage, by number or by name (`--until 5`, `--until tickets`). |
| `--no-design` or `--sem-design` | Skips stage 4; tickets and tests use the spec instead of the design. |
| `--economy` or `--economico` | Uses the "econômico" (economy) column of the model routing. |
| `--small` or `--pequeno` | Small change (up to 3 tickets) to an existing system: fewer questions, short spec, no design and no cost pause. Tests, security, code review, impact check and gate stay the same. |

### During the pipeline

Type in the conversation:

| Command | What it does |
|---|---|
| `status` | Table of running subagents (ticket, model, time, budget) and the current stage or wave. |
| `continue` or `continuar` | After `/compact`: rereads `state.md` and continues from the next step. After `/clear` (cheaper), use `/molbytes:molbytes-scaffold continue`. |
| `approved` or `aprovado`, or what to change | Answer to the pauses: spec (stage 2) and plan and cost (6). Defects found in stages 8 to 11 are fixed without asking; you are asked only when the fix needs a decision of yours. |

Recommended in Claude Code: `/model sonnet` in the main session (the heavy
stages already use opus in the subagents) and, at the points the skill
tells you (end of stages 2, 5, 8 and 9 and of each wave in stage 7),
`/clear` followed by `/molbytes:molbytes-scaffold continue`: the session
starts over light, from `state.md`. `/compact` also works, but costs more.

## Highlights

<details>
<summary>See the pipeline features and safeguards</summary>

- **Resumable:** `state.md` + git are the source of truth. At the pause
  points, `/clear` and `/molbytes:molbytes-scaffold continue` (the same
  command works in a new session); after `/compact`, just `continue`.
- **Extensible:** an extension skill adds rules per stack, domain or
  compliance without changing the pipeline; the contract is in
  `references/extensoes.md`.
- **Changing an existing system:** the skill looks for the system's
  documentation (inside the project or elsewhere) and updates it along with
  the code; without documentation, it only changes the system. Small changes
  cost less: risks only for what changes, and design is skipped when there is
  no new screen.
- **Code map:** `.project/mapa-codigo.md` says where each thing lives
  (structure, entry points, modules, contracts, commands), stamped with the
  commit it describes. It is updated from the diff and checked at the gate,
  so a new round starts from the map instead of rediscovering the code.
- **Round history:** `.project/historico.md` keeps a short entry per round
  (request, commits, areas, decisions, what was left out) and the changes
  made outside the pipeline, so "when and why did this change?" has an
  answer without opening each phase.
- **Impact outside the diff:** when changing a system, a second review reads
  the whole round's diff for what it can break outside itself (procedures,
  jobs, config, other systems, old data). Each risk names the fact that
  makes the change safe, checked or not, and whether it is hard to undo.
  A real bug or an unproven high-impact risk is fixed, or accepted by you,
  before the gate.
- **Tests locked by a commit:** after stage 8 writes the tests, their files
  and commit are recorded. After every fix the orchestrator diffs them
  itself; a changed test goes to you (accept or undo), and the gate needs the
  diff empty.
- **The interview confirms what it already knows:** a decision that the
  project's `CLAUDE.md`, the round history or the code map already answer is
  asked as a confirmation with its source, and the history counts asked
  versus confirmed questions.
- **Documents outside the project, if you want:** spec, design and reports
  live in `.project/` or in a separate folder with its own git, so the
  client's project stays clean. See
  [INSTALL.md](INSTALL.md#where-the-documents-live).
- **Parallelism without conflicts:** tickets in the same wave never touch the
  same files; an `INFRA-000` ticket sets up structure, tests and dependencies
  before anything else. Waves come from a script (`scripts/ondas.py`), not
  from the model: it checks dependencies, file conflicts and missing or
  invented tickets.
- **Model routing per ticket:** payments, auth, offline sync and concurrency
  go to the strong tier; config and trivial CRUD to the light tier; the rest
  to medium. Each platform maps the tier to one of its own models. When tests
  fail, it retries on the same model and then moves up one tier.
- **Security at both ends:** threat model and testable requirements before
  the code; gitleaks, semgrep and trivy (via Docker) + an OWASP review after.
  Every fix starts with a test that reproduces the failure and is verified by
  another agent.
- **Watchdog:** turn limit per subagent (where the platform has one), time
  budget in `.project/runs.log`, and a `status` command at any time
  (implementers run in the background).
- **Lightweight main session:** it only orchestrates. Every fix (tests,
  security, review, merge) goes to an implementer as a fix ticket, and the
  stage 11 tests and rescan run in subagents.
- **Test plan with fixes:** each requirement becomes an item in a test plan;
  whatever fails is fixed in the code (without loosening the test) and tested
  again; manual tests go into the report as a checklist.
- **No made-up numbers:** reports only contain what tests and tools showed.

</details>

## Structure

| Path | Contents |
|---|---|
| [Skill](skills/molbytes-scaffold/SKILL.md) | Orchestrator instructions. |
| [Stages](skills/molbytes-scaffold/references/stages.md) and [references](skills/molbytes-scaffold/references/) | Workflow, model routing, state, tests, security and extensions. |
| [Scripts](skills/molbytes-scaffold/scripts/) | Tools for waves, resuming, logs and archiving. |
| [Agents](agents/) | Source definitions for the eight subagents. |
| [Tests](tests/) and [CI](.github/workflows/check.yml) | Script tests and adapter checks. |
| [Claude Code manifest](.claude-plugin/plugin.json) | Source for version, authorship and metadata. |
| [Adapters](adapters/) | Generated files for [Codex](adapters/codex/), [Gemini CLI](adapters/gemini-cli/) and [Cursor](adapters/cursor/). |

Edit the sources in skills, agents and the Claude Code manifest. Then run
[the generator](adapters/build.py) and check the outputs.

    python adapters/build.py
    python adapters/build.py --check

## Status

The current release is v0.42.0. The pipeline has a history of real projects
in Claude Code. CI checks the scripts and the generated adapters. See the
[platform guides](INSTALL.md), [safeguards](SALVAGUARDAS.md) and
[release history](CHANGELOG.md). Plan a professional pentest before processing
real payments.

## Author

Created by **Roberto Molina**, founder of **MolBytes**.

- Website: [www.molbytes.io](https://www.molbytes.io)
- Project page: [molbytes.io/en/projetos/molbytes-scaffold](https://www.molbytes.io/en/projetos/molbytes-scaffold)

## Support and contact

Questions, suggestions or company use: reach MolBytes through the website
[www.molbytes.io](https://www.molbytes.io).

## License

[MIT](LICENSE): free to use, modify and distribute, keeping the MolBytes
copyright notice.
