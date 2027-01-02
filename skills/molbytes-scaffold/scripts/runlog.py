"""Grava o `.project/runs.log` do watchdog (molbytes.scaffold).

O orquestrador não escreve a linha à mão: numa execução real, a coluna de
minutos passou a receber turnos, o status ganhou frases livres e linhas
perderam a data, e o que lê o log (o `status`, a calibração do roteamento)
passou a contar errado. O script carimba a hora, calcula os minutos pelo
relógio e só aceita os status da lista. Só biblioteca padrão do Python 3.8+.

    python runlog.py <documentos> start <agente> <ticket> <nível>/<modelo> <orçamento min> [--id ID]
    python runlog.py <documentos> end <agente> <ticket> <ok|parcial|travado|falhou> (--tokens N | --sem-tokens) [--id ID] [--turnos N] [--nota TEXTO] [--duracao-ms N] [--modelo ID]
    python runlog.py <documentos> tokens --id <ID> <N>
    python runlog.py <documentos> abertos

`--duracao-ms` é a duração que a plataforma mediu (`durationMs` no aviso de
término do Claude Code). Com ela, os minutos saem da duração, não do relógio,
e um END gravado 5 min ou mais depois do fim ganha a nota "END gravado N min
depois do fim": numa execução real, o END gravado na manhã seguinte saiu com
818 min para um agente que levou 13, e sujou a calibração.

`end` pede `--tokens` (o total que a plataforma mostra no resultado ou no
aviso de término) ou `--sem-tokens` quando ela não mostra nenhum: numa
execução real, um terço dos END saiu sem tokens e a calibração do roteamento
por custo ficou sem dado. `--sem-tokens` grava `?`.

`tokens --id <ID> <N>` (ou `tokens <N> --id <ID>`) completa o END dessa
tentativa gravado com `? tokens`: em segundo plano, o relatório do subagente
pode chegar antes do aviso de término, que é onde vem o total. Recusa sem END
com esse id, END que já tem número ou N que não é inteiro.

`start` de `scaffold-implementer` num ticket `FIX-*` recusa sem
reconhecimento: nem `<documentos>/reconhecimento-<ticket>.md` (ou numa
subpasta), nem a linha `reconhecimento:` em `<documentos>/tickets/<ticket>.md`
com o caminho ou `dispensado: <motivo>`. Em execuções reais, o ticket de
correção escrito sem reconhecimento trazia afirmações erradas sobre o código.
O mesmo `start` recusa o `FIX-*` cuja linha `arquivos:` lista mais de 8
caminhos distintos, salvo a linha `grande: <motivo>` no ticket: numa execução
real, correções com 10 a 14 achados e ~8 arquivos paravam no limite de turnos
no meio, e cada parcial custava uma tentativa inteira.

Com `<documentos>/testes-travados.txt`, o `start` de `scaffold-implementer`
num ticket `FIX-*` ou `SECURITY-*` recusa sem os campos `muda:` e `travados:`
preenchidos em `<documentos>/tickets/<ticket>.md`: o que a correção altera e o
que a conferência com `travados-afetados.py --correcoes` mostrou. Em execuções
reais, a medição era pulada ou lida por cima, e a correção parava no meio por
um teste travado que ninguém tinha liberado.

`start` de `scaffold-architect` num ticket `MAPA*` recusa quando
`<documentos>/mapa-codigo.md` já tem a linha `Commit:` e
`<documentos>/mapa-diff.txt` falta ou está vazio (mapa-codigo.md,
"Atualizar"). O architect não tem shell: em execuções reais, sem a lista do
diff, ele atualizou o mapa por pistas e pediu segunda passagem.

`start` com o modelo Fable (`forte/fable`) recusa sem a linha
`Fable autorizado: <ticket>` no `state.md`: o uso é decisão do usuário, ticket
a ticket (model-routing.md, "Fable").

`--modelo` grava na nota o ID exato do modelo que rodou (ex.:
`claude-opus-5-6`), quando a plataforma o mostra: o nome curto aponta para a
versão mais nova, e sem o ID não dá para comparar uma versão com outra.

Formato (watchdog.md):

    <início ISO> | START | <agente> | <ticket ou estágio> | <nível>/<modelo> | orçamento <min> | tentativa <id>
    <fim ISO> | END | <agente> | <ticket ou estágio> | ok|parcial|travado|falhou | <min reais> | <tokens> tokens | <nota> | tentativa <id>

`start` gera um id se a chamada não informar um. `end` fecha a tentativa
indicada, validando agente e ticket. Sem id, o par agente/ticket precisa ter
um único START aberto. A nota tem campo próprio, vazio quando só há id.
`abertos` lista os START sem END com tempo, orçamento e id, quando houver.
"""
from __future__ import annotations

import os
import re
import sys
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

STATUS = ("ok", "parcial", "travado", "falhou")
SEP = " | "
ID = r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}"


# Primeiro estágio de cada papel. O START recusa o papel enquanto o `state.md` não fechou
# o estágio anterior: numa execução real, a onda 1 saiu com o 6 ainda "em pausa de
# aprovação" no estado, e uma sessão limpa retomaria pedindo a aprovação de novo.
# Arquiteto e testador ficam de fora: o mapa do código e a sondagem rodam cedo.
ESTAGIO_DO_PAPEL = {"designer": 4, "planner": 5, "router": 6, "implementer": 7, "security": 9, "reviewer": 10}


def conferir_estagio(pasta: Path, agente: str, ticket: str) -> None:
    papel = re.search(r"scaffold-([a-z]+)$", agente.strip())
    primeiro = ESTAGIO_DO_PAPEL.get(papel[1]) if papel else None
    if primeiro is None or not (pasta / "state.md").exists():
        return
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("validar_estado", Path(__file__).with_name("validar-estado.py"))
        validar = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(validar)
        proximo = validar.proximo_estagio(pasta)
    except Exception:
        return
    # Trabalho do próprio estágio aberto (`4-fix-design`: correção do protótipo antes da aprovação).
    if proximo is not None and proximo < primeiro and not re.match(rf"{proximo}(?!\d)", ticket.strip()):
        raise ValueError(
            f"o state.md ainda está no estágio {proximo} e {agente} é do estágio {primeiro}. "
            f"Feche o estágio {proximo} antes de lançar (marque o item, reescreva o Próximo passo, "
            f"rode validar-estado.py transicao e commite). Trabalho do próprio estágio {proximo} leva o "
            f"número dele no ticket (`{proximo}-<descrição>`). Se o estágio {proximo} já fechou, o checklist "
            f"está fora do modelo: o validador lê só os itens da seção `## Estágios`")


def conferir_reconhecimento(pasta: Path, agente: str, ticket: str) -> None:
    """Ticket de correção (`FIX-*`) do implementador só sai com reconhecimento feito ou dispensado."""
    ticket = ticket.strip()
    if not re.fullmatch(r"(?:molbytes:)?scaffold-implementer", agente.strip()) or not ticket.upper().startswith("FIX-"):
        return
    import glob
    if (pasta / f"reconhecimento-{ticket}.md").exists() or any(pasta.glob(f"**/reconhecimento-{glob.escape(ticket)}.md")):
        return
    arquivo = pasta / "tickets" / f"{ticket}.md"
    texto = arquivo.read_text(encoding="utf-8-sig") if arquivo.exists() else ""
    for linha in texto.splitlines():
        campo = re.match(r"\s*(?:[-*+]\s+)?\**reconhecimento\**\s*:\s*\**\s*(.*)$", linha, re.I)
        if not campo:
            continue
        valor = campo[1].strip().strip("`").strip()
        dispensa = re.match(r"dispensad[oa]\b\**\s*[:\u2014\u2013-]?\s*(.*)$", valor, re.I)
        if dispensa:
            if dispensa[1].strip(" .`*"):
                return
        elif re.search(r"[/\\]|\.md\b", valor):
            return
    raise ValueError(
        f"o ticket de correção {ticket} não tem reconhecimento. Grave antes "
        f"{pasta / f'reconhecimento-{ticket}.md'} (stages.md, «Reconhecimento») ou acrescente a "
        f"{arquivo} a linha `- **reconhecimento:** <caminho do reconhecimento>`, ou "
        f"`- **reconhecimento:** dispensado: <motivo>` quando a causa foi provada por um teste ou uma saída vista")


MAX_ARQUIVOS_FIX = 8


def conferir_tamanho(pasta: Path, agente: str, ticket: str) -> None:
    """Ticket de correção (`FIX-*`) do implementador com mais de 8 arquivos precisa ser dividido (ou ter `grande:`)."""
    ticket = ticket.strip()
    if not re.fullmatch(r"(?:molbytes:)?scaffold-implementer", agente.strip()) or not ticket.upper().startswith("FIX-"):
        return
    arquivo = pasta / "tickets" / f"{ticket}.md"
    if not arquivo.exists():
        return
    linhas = arquivo.read_text(encoding="utf-8-sig").splitlines()
    proximo_campo = re.compile(r"\s*(?:[-*+]\s+)?\*\*[^*:]+:\*\*|\s*#")
    caminhos = set()
    em_arquivos = False
    for linha in linhas:
        grande = re.match(r"\s*(?:[-*+]\s+)?\**grande\**\s*:\s*\**\s*(.*)$", linha, re.I)
        if grande and grande[1].strip(" .`*"):
            return
        if re.match(r"\s*(?:[-*+]\s+)?\**arquivos\**\s*:", linha, re.I):
            em_arquivos = True
        elif em_arquivos and proximo_campo.match(linha):
            em_arquivos = False
        if em_arquivos:
            caminhos.update(re.findall(r"`([^`]+)`", linha))
    if len(caminhos) > MAX_ARQUIVOS_FIX:
        raise ValueError(
            f"o ticket de correção {ticket} lista {len(caminhos)} arquivos: divida em partes sem arquivo em comum "
            f"(stages.md, «Ticket de correção») ou acrescente ao ticket a linha `- **grande:** <motivo>`.")


def _campo(texto: str, nome: str) -> str:
    """O valor de um campo do ticket, inclusive nas linhas seguintes, até o próximo campo ou título."""
    dentro, partes = False, []
    for linha in texto.splitlines():
        campo = re.match(rf"\s*(?:[-*+]\s+)?\**{nome}\**\s*:\s*\**\s*(.*)$", linha, re.I)
        if campo:
            dentro = True
            partes.append(campo[1])
        elif re.match(r"\s*(?:[-*+]\s+)?(?:\*\*[^*:]+(?::\*\*|\*\*\s*:)|[a-z_]+:\s)|\s*#", linha, re.I):
            dentro = False
        elif dentro:
            partes.append(linha)
    return " ".join(partes).strip(" .`*-")


def conferir_travados(pasta: Path, agente: str, ticket: str) -> None:
    """Com testes travados, a correção (`FIX-*`, `SECURITY-*`) só sai com `muda` e `travados` preenchidos."""
    ticket = ticket.strip()
    if (not re.fullmatch(r"(?:molbytes:)?scaffold-implementer", agente.strip())
            or not ticket.upper().startswith(("FIX-", "SECURITY-")) or not (pasta / "testes-travados.txt").exists()):
        return
    arquivo = pasta / "tickets" / f"{ticket}.md"
    texto = arquivo.read_text(encoding="utf-8-sig") if arquivo.exists() else ""
    faltam = [nome for nome in ("muda", "travados")
              if re.fullmatch(r"(?:pendente|\?|<.*>)?", _campo(texto, nome), re.I)]
    if faltam:
        raise ValueError(
            f"o ticket de correção {ticket} não tem {' nem '.join(f'`{n}:`' for n in faltam)} em {arquivo}. "
            f"Preencha `- **muda:** <nomes em crase, ou nada>`, rode `travados-afetados.py {pasta} --correcoes {ticket}`, "
            f"leia os travados listados e grave `- **travados:** <os que o usuário liberou, ou nenhum impede a correção>` "
            f"(stages.md, «Correções»)")


def conferir_mapa(pasta: Path, agente: str, ticket: str) -> None:
    """Atualização do mapa (`MAPA*` do architect) só sai com a lista do diff gravada."""
    if not re.fullmatch(r"(?:molbytes:)?scaffold-architect", agente.strip()) or not ticket.strip().upper().startswith("MAPA"):
        return
    mapa = pasta / "mapa-codigo.md"
    if not mapa.exists() or not re.search(r"^\W*Commit\W*:\s*\S", mapa.read_text(encoding="utf-8-sig"), re.M):
        return
    diff = pasta / "mapa-diff.txt"
    if diff.exists() and diff.read_text(encoding="utf-8-sig").strip():
        return
    raise ValueError(
        f"o mapa já tem `Commit:` e falta a lista do diff. Grave antes "
        f"`git diff --name-status <Commit> HEAD -- . ':(exclude).project' > {diff}` "
        f"(mapa-codigo.md, «Atualizar»); diff vazio: o mapa está em dia, não lance o architect")


def conferir_fable(pasta: Path, ticket: str, nivel: str) -> None:
    """Fable só sai com o ticket na linha `Fable autorizado:` do `state.md`."""
    if not re.search(r"(?<![a-z])fable(?![a-z])", nivel, re.I):
        return
    estado = pasta / "state.md"
    texto = estado.read_text(encoding="utf-8-sig") if estado.exists() else ""
    ticket = _limpo(ticket)
    for linha in re.findall(r"^[ \t]*(?:- +)?\**Fable autorizado\**:\**(.*)$", texto, re.M | re.I):
        if re.search(rf"(?<![\w-]){re.escape(ticket)}(?![\w-])", linha):
            return
    raise ValueError(
        f"o uso do Fable em {ticket} não está autorizado. Pergunte ao usuário (model-routing.md, «Fable») e, com o "
        f"sim, grave em {estado} a linha `Fable autorizado: {ticket} (<data>)`")


def completar_tokens(texto: str, tentativa: str, tokens: str) -> tuple:
    """(texto novo, linha nova): o END da tentativa com `? tokens` passa a ter o total."""
    _validar_id(tentativa)
    if not re.fullmatch(r"\d+", tokens.strip()):
        raise ValueError(f"tokens deve ser um número inteiro, não {tokens!r}")
    fins = [item for item in ler(texto) if item["tipo"] == "END" and item["tentativa"] == tentativa]
    if not fins:
        raise LookupError(f"nenhum END com id {tentativa} no runs.log")
    if len(fins) > 1:
        raise LookupError(f"mais de um END com id {tentativa} no runs.log")
    fim, = fins
    if fim["resto"][2] != "? tokens":
        raise ValueError(f"o END da tentativa {tentativa} já tem {fim['resto'][2]}")
    linhas = texto.splitlines(keepends=True)
    original = linhas[fim["linha"] - 1]
    nova = re.sub(r"\|\s*\?\s+tokens\s*\|", f"| {tokens.strip()} tokens |", original, count=1)
    linhas[fim["linha"] - 1] = nova
    return "".join(linhas), nova.rstrip("\r\n")


def agora() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def _data(texto: str) -> datetime | None:
    try:
        quando = datetime.fromisoformat(texto.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return quando if quando.tzinfo else quando.replace(tzinfo=timezone.utc)


def _limpo(texto: str) -> str:
    """Um campo não pode ter `|` nem quebra de linha: viraria outro campo."""
    return re.sub(r"\s+", " ", texto.replace("|", "/")).strip()


def _validar_id(tentativa: str) -> str:
    if not re.fullmatch(ID, tentativa):
        raise ValueError("id deve começar por letra ASCII ou dígito e ter até 128 caracteres. "
                         "Use letras ASCII, dígitos, ponto, _ ou -.")
    return tentativa


def ler(texto: str) -> list:
    """Lê linhas antigas e linhas com identificação da tentativa."""
    linhas = []
    for numero, linha in enumerate(texto.splitlines(), 1):
        partes = [p.strip() for p in linha.split("|")]
        if len(partes) < 5 or partes[1] not in ("START", "END"):
            continue
        campo = 6 if partes[1] == "START" else 8
        marca = re.fullmatch(rf"tentativa ({ID})", partes[campo]) if len(partes) == campo + 1 else None
        if marca is None and len(partes) > campo and re.match(r"tentativa\b", partes[campo], re.I | re.ASCII):
            continue
        linhas.append({"linha": numero, "tipo": partes[1], "quando": _data(partes[0]),
                       "agente": partes[2], "ticket": partes[3],
                       "resto": partes[4:campo] if marca else partes[4:],
                       "tentativa": marca[1] if marca else None})
    return linhas


def _chave(item: dict) -> tuple:
    return item["agente"], item["ticket"], item["tentativa"]


def abertos(texto: str) -> list:
    """START sem END, na ordem do log. Pares legados seguem a ordem antiga."""
    pilha = []
    for item in ler(texto):
        if item["tipo"] == "START":
            pilha.append(item)
            continue
        for i in range(len(pilha) - 1, -1, -1):
            if _chave(pilha[i]) == _chave(item):
                del pilha[i]
                break
    return pilha


def linha_start(quando: datetime, agente: str, ticket: str, nivel: str, orcamento: str,
                tentativa: str | None = None) -> str:
    if not re.fullmatch(r"\d+", orcamento.strip()):
        raise ValueError(f"orçamento deve ser um número de minutos, não {orcamento!r}")
    if "/" not in nivel:
        raise ValueError(f"nível deve vir como <nível>/<modelo> (ex.: medio/sonnet), não {nivel!r}")
    agente, ticket = _limpo(agente), _limpo(ticket)
    if not agente or not ticket:
        raise ValueError("agente e ticket precisam ser preenchidos")
    campos = [quando.isoformat(), "START", agente, ticket, _limpo(nivel), f"orçamento {orcamento.strip()}"]
    if tentativa is not None:
        campos.append(f"tentativa {_validar_id(tentativa)}")
    return SEP.join(campos)


def linha_end(texto: str, quando: datetime, agente: str, ticket: str, status: str,
              tokens: str | None = None, turnos: str | None = None, nota: str | None = None,
              tentativa: str | None = None, duracao_ms: str | None = None, modelo: str | None = None) -> str:
    status = status.strip().lower()
    if status not in STATUS:
        raise ValueError(f"status {status!r} fora da lista: {', '.join(STATUS)} (o resto vai em --nota)")
    agente, ticket = _limpo(agente), _limpo(ticket)
    if tentativa is not None:
        _validar_id(tentativa)
    candidatos = [s for s in abertos(texto) if _chave(s)[:2] == (agente, ticket)
                  and (tentativa is None or s["tentativa"] == tentativa)]
    if not candidatos:
        identificador = f" com id {tentativa}" if tentativa is not None else ""
        raise LookupError(f"nenhum START aberto de {agente} / {ticket}{identificador} no runs.log")
    if len(candidatos) > 1:
        ids = ", ".join(s["tentativa"] or f"linha {s['linha']} sem id" for s in candidatos)
        raise LookupError(f"mais de um START aberto de {agente} / {ticket} ({ids}). "
                          "Feche tentativas identificadas com --id.")
    aberto, = candidatos
    if aberto["quando"] is None:
        raise LookupError(f"o START da linha {aberto['linha']} não tem data legível")
    passou = max(0.0, (quando - aberto["quando"]).total_seconds() / 60)
    minutos, atraso = round(passou), ""
    if duracao_ms is not None:
        if not re.fullmatch(r"\d+", duracao_ms.strip()):
            raise ValueError(f"duração deve ser um número de milissegundos, não {duracao_ms!r}")
        duracao = int(duracao_ms.strip()) / 60000
        if duracao > passou + 1:
            raise ValueError(f"duração de {round(duracao)} min maior que o tempo desde o START ({round(passou)} min)")
        minutos = round(duracao)
        if passou - duracao >= 5:
            atraso = f"END gravado {round(passou - duracao)} min depois do fim"
    if tokens is not None and not re.fullmatch(r"\d+", tokens.strip()):
        raise ValueError(f"tokens deve ser um número, não {tokens!r}")
    if turnos is not None and not re.fullmatch(r"\d+", turnos.strip()):
        raise ValueError(f"turnos deve ser um número, não {turnos!r}")
    extra = "; ".join(x for x in [f"turnos {turnos.strip()}" if turnos else "", f"modelo {_limpo(modelo)}" if modelo else "",
                                  _limpo(nota or ""), atraso] if x)
    campos = [quando.isoformat(), "END", agente, ticket, status, str(minutos), f"{tokens.strip() if tokens else '?'} tokens"]
    if extra or aberto["tentativa"] is not None:
        campos.append(extra)
    if aberto["tentativa"] is not None:
        campos.append(f"tentativa {aberto['tentativa']}")
    return SEP.join(campos)


def _opcoes(args: list, nomes: tuple) -> tuple:
    valores, soltos, i = {n: None for n in nomes}, [], 0
    while i < len(args):
        if args[i] in valores:
            if i + 1 == len(args) or args[i + 1] in valores:
                raise ValueError(f"falta um valor para {args[i]}")
            if valores[args[i]] is not None:
                raise ValueError(f"opção repetida: {args[i]}")
            valores[args[i]] = args[i + 1]
            i += 2
        else:
            soltos.append(args[i])
            i += 1
    return valores, soltos


@contextmanager
def _trava(arquivo: Path):
    """Serializa os comandos sem bloquear leitores externos do runs.log."""
    # O arquivo de trava precisa permanecer no lugar para todos os processos
    # abrirem a mesma trava, inclusive enquanto outro espera para adquirir.
    with arquivo.with_suffix(".log.lock").open("a+b") as trava:
        if os.name == "nt":
            from msvcrt import LK_LOCK, LK_UNLCK, locking

            trava.seek(0)
            locking(trava.fileno(), LK_LOCK, 1)
            try:
                yield
            finally:
                trava.seek(0)
                locking(trava.fileno(), LK_UNLCK, 1)
        else:
            from fcntl import LOCK_EX, LOCK_UN, flock

            flock(trava, LOCK_EX)
            try:
                yield
            finally:
                flock(trava, LOCK_UN)


def _listar_abertos(arquivo: Path) -> None:
    if not arquivo.exists():
        return
    with _trava(arquivo):
        pendentes = abertos(arquivo.read_text(encoding="utf-8"))
    momento = agora()
    for s in pendentes:
        passou = "?" if s["quando"] is None else str(round((momento - s["quando"]).total_seconds() / 60))
        orcamento = next((re.sub(r"\D", "", c) for c in s["resto"] if "orçamento" in c or "orcamento" in c), "?")
        id_texto = f" | tentativa {s['tentativa']}" if s["tentativa"] is not None else ""
        print(f"{s['ticket']} | {s['agente']} | {s['resto'][0]} | {passou} min | orçamento {orcamento or '?'}{id_texto}")


def main(args: list) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    uso = "\n".join(l.strip() for l in __doc__.splitlines() if l.strip().startswith("python runlog.py"))
    if len(args) < 2:
        print(uso)
        return 2
    pasta, comando, resto = Path(args[0]), args[1], args[2:]
    arquivo = pasta / "runs.log"
    try:
        if comando == "start":
            opcoes, soltos = _opcoes(resto, ("--id",))
            if len(soltos) != 4:
                print(uso)
                return 2
            tentativa = opcoes["--id"] if opcoes["--id"] is not None else uuid4().hex
            nova = linha_start(agora(), *soltos, tentativa=tentativa)
            conferir_estagio(pasta, soltos[0], soltos[1])
            conferir_fable(pasta, soltos[1], soltos[2])
            conferir_reconhecimento(pasta, soltos[0], soltos[1])
            conferir_tamanho(pasta, soltos[0], soltos[1])
            conferir_travados(pasta, soltos[0], soltos[1])
            conferir_mapa(pasta, soltos[0], soltos[1])
            pasta.mkdir(parents=True, exist_ok=True)
        elif comando == "end":
            sem_tokens = "--sem-tokens" in resto
            opcoes, soltos = _opcoes([a for a in resto if a != "--sem-tokens"],
                                    ("--tokens", "--turnos", "--nota", "--id", "--duracao-ms", "--modelo"))
            if len(soltos) != 3:
                print(uso)
                return 2
            if opcoes["--tokens"] is None and not sem_tokens:
                raise ValueError("falta --tokens <total que a plataforma mostrou>; se ela não mostra nenhum, "
                                 "use --sem-tokens")
            if opcoes["--tokens"] is not None and sem_tokens:
                raise ValueError("--tokens e --sem-tokens juntos")
            if not arquivo.exists():
                raise LookupError("runs.log ainda não tem um START")
        elif comando == "tokens":
            opcoes, soltos = _opcoes(resto, ("--id",))
            if len(soltos) != 1 or opcoes["--id"] is None:
                print(uso)
                return 2
            if not arquivo.exists():
                raise LookupError("runs.log ainda não existe")
            with _trava(arquivo):
                texto, nova = completar_tokens(arquivo.read_text(encoding="utf-8"), opcoes["--id"], soltos[0])
                with arquivo.open("w", encoding="utf-8", newline="") as saida:
                    saida.write(texto)
            print(nova)
            return 0
        elif comando == "abertos" and not resto:
            _listar_abertos(arquivo)
            return 0
        else:
            print(uso)
            return 2
        with _trava(arquivo):
            texto = arquivo.read_text(encoding="utf-8") if arquivo.exists() else ""
            if comando == "start":
                if any(item["tentativa"] == tentativa for item in ler(texto)):
                    raise ValueError(f"tentativa {tentativa} já existe no runs.log")
            else:
                nova = linha_end(texto, agora(), *soltos, tokens=opcoes["--tokens"],
                                 turnos=opcoes["--turnos"], nota=opcoes["--nota"], tentativa=opcoes["--id"],
                                 duracao_ms=opcoes["--duracao-ms"], modelo=opcoes["--modelo"])
            separador = "" if not texto or texto.endswith("\n") else "\n"
            with arquivo.open("a", encoding="utf-8", newline="\n") as saida:
                saida.write(f"{separador}{nova}\n")
    except (ValueError, LookupError) as erro:
        print(f"erro: {erro}. Nada gravado.")
        return 1
    except OSError as erro:
        print(f"erro ao acessar {arquivo}: {erro}")
        return 1
    print(nova)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
