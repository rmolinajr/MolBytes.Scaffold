"""Confere o estado gravado e as evidências verificáveis do gate, sem escrever arquivos.

    python validar-estado.py <documentos> retomar [--repo <projeto>]
    python validar-estado.py <documentos> transicao <estágio fechado> <próximo|fim> [--repo <projeto>]
    python validar-estado.py <documentos> gate [--repo <projeto>]

Códigos de saída: 0 verificações válidas, 1 bloqueio, 2 evidência inconclusiva
ou invocação inválida, 3 gate sem bloqueio mas com achado crítico ou alto que o
usuário aceitou (`pendencias`): a rodada termina como "concluído com pendências". Ao fechar o 8, o 9 e o 10, `transicao` também confere o
plano de teste e a trava, inclusive teste criado por uma correção e fora de
`testes-travados.txt` (no 9, ainda `security/comandos.sh`). O JSON distingue a
conferência do script das decisões e verificações manuais que ainda cabem ao
orquestrador.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
import unicodedata
from pathlib import Path


if __name__ == "__main__":
    sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location("fechar_onda", Path(__file__).with_name("fechar-onda.py"))
fechar_onda = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fechar_onda)
ondas = fechar_onda.ondas

EXTENSOES_TESTE = {".py", ".cs", ".vb", ".fs", ".java", ".kt", ".scala", ".go", ".rs", ".rb", ".php", ".js", ".jsx",
                   ".mjs", ".cjs", ".ts", ".tsx", ".vue", ".svelte", ".swift", ".m", ".c", ".cc", ".cpp", ".dart",
                   ".ex", ".exs", ".clj", ".lua", ".sql", ".razor"}
ESTAGIOS = {
    "grill-me": 1, "spec": 2, "risks-tech-debt": 3, "design": 4, "tickets": 5,
    "assign-to-agents": 6, "implement": 7, "tests": 8, "security": 9,
    "code-review": 10, "final": 11,
}
ID_CICLO = r"R[0-9]+[a-z][0-9]*"
TITULO_CICLO = rf"(?:ciclo\b|rodada\b|{ID_CICLO}\b)"
CHECKLIST = re.compile(
    rf"^#{{2,6}}[ \t]+(?P<cabecalho>{TITULO_CICLO}[^\n]*)"
    r"|(?:^[ \t]*[-*]|·)[ \t]*\[(?P<marca>[ xX])\][ \t]*(?:\*\*)?(?P<inicio>\d+)\b"
    r"(?:[ \t]*(?:a|até|to|-|–)[ \t]*(?P<fim>\d+)\b)?(?P<descricao>[^\n·]*)",
    re.MULTILINE | re.IGNORECASE,
)
MANUAL_GATE = (
    "Conferir a suíte completa e as falhas da base registradas no modo alteração.",
    "Conferir as evidências do rescan e as justificativas dos aceites.",
    "Conferir críticos do code review, impacto fora do diff e documentação afetada.",
    "Registrar pendências, premissas abertas e a limpeza de branches e worktrees.",
)


def texto(arq: Path) -> str:
    return arq.read_text(encoding="utf-8-sig")


def campo(texto_estado: str, nome: str) -> str:
    marcador = re.search(rf"^[ \t]*(?:- +)?{re.escape(nome)}:[ \t]*([^\r\n]*)", texto_estado, re.MULTILINE)
    return marcador.group(1).strip() if marcador else ""


def normalizado(valor: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", valor.casefold()) if not unicodedata.combining(c))


def numero_estagio(valor: str) -> int:
    nome = valor[3:] if valor.startswith("to-") else valor
    numero = int(valor) if valor.isascii() and valor.isdecimal() else ESTAGIOS.get(nome, 0)
    if numero not in ESTAGIOS.values():
        raise ValueError(f"estágio inválido: {valor}")
    return numero


def ordem_ciclo(ciclo: str) -> tuple:
    """`r4c` < `r5b` < `r5b1` < `r5b2` < `r10a`."""
    numero, letra, parte = re.fullmatch(r"r(\d+)([a-z])(\d*)", ciclo).groups()
    return int(numero), letra, int(parte or 0)


def proximo_estagio(pasta: Path) -> int | None:
    """Próximo estágio pelo checklist do `state.md`; None sem estado legível ou com todos marcados."""
    relatorio = {"bloqueios": [], "inconclusivos": []}
    try:
        estado = texto(pasta / "state.md")
    except (OSError, UnicodeError):
        return None
    marcas, _ = ler_checklist(estado, relatorio)
    return ler_estado(estado, marcas, relatorio)[0]


def ler_checklist(estado: str, relatorio: dict) -> tuple[dict[int, bool], int]:
    secao = re.search(
        rf"^##[ \t]+Est[aá]gios?[ \t]*$([\s\S]*?)(?=^#[ \t]|^##[ \t]+(?![ \t]|{TITULO_CICLO})|\Z)",
        estado, re.MULTILINE | re.IGNORECASE,
    )
    checklist = secao.group(1) if secao else estado
    deslocamento = secao.start(1) if secao else 0
    inicio_ciclo = {}
    eventos = []
    ciclo_da_secao = ciclo_atual = None
    for item in CHECKLIST.finditer(checklist):
        posicao = deslocamento + item.start()
        if item["cabecalho"] is not None:
            identificador = re.search(rf"\b{ID_CICLO}\b", item["cabecalho"], re.IGNORECASE)
            ciclo_da_secao = identificador[0].lower() if identificador else posicao
            ciclo_atual = ciclo_da_secao
            inicio_ciclo[ciclo_atual] = posicao
            continue
        descricao = re.split(r"\s[—–-]\s|[—,;:]", item["descricao"], maxsplit=1)[0]
        identificador = re.search(rf"\b{ID_CICLO}\b", descricao, re.IGNORECASE)
        ciclo = identificador[0].lower() if identificador else ciclo_da_secao
        if ciclo is not None:
            ciclo_atual = ciclo
            inicio_ciclo.setdefault(ciclo, posicao)
        eventos.append((ciclo, item))

    # Ciclo com nome (R4c, R5b2): vale o mais novo pelo nome, não o último no arquivo.
    # O fechamento de um ciclo pode ser gravado depois do primeiro item do seguinte.
    nomeados = [c for c in inicio_ciclo if isinstance(c, str)]
    if isinstance(ciclo_atual, str) and nomeados:
        ciclo_atual = max(nomeados, key=ordem_ciclo)

    marcas = {}
    for ciclo, item in eventos:
        if ciclo is not None and ciclo != ciclo_atual:
            continue
        inicio = int(item["inicio"])
        fim = int(item["fim"]) if item["fim"] else inicio
        if not 1 <= inicio <= fim <= 11:
            relatorio["inconclusivos"].append(f"Intervalo de estágios inválido: {inicio} a {fim}.")
            continue
        concluido = item["marca"] != " "
        for numero in range(inicio, fim + 1):
            if numero in marcas and marcas[numero] != concluido:
                relatorio["bloqueios"].append(f"Estágio {numero} tem marcas contraditórias no checklist.")
            marcas[numero] = concluido
    return marcas, inicio_ciclo.get(ciclo_atual, 0)


def ler_estado(estado: str, marcas: dict[int, bool], relatorio: dict) -> tuple[int | None, int | None, bool]:
    flags = campo(estado, "Flags")
    flags_presentes = set(re.findall(r"--[a-z-]+", flags))
    alteracao = normalizado(campo(estado, "Modo")).startswith("alteracao")
    pular_design = bool(flags_presentes & {"--sem-design", "--no-design"})
    if alteracao and flags_presentes & {"--pequeno", "--small"}:
        pular_design = True
    exigidos = list(range(1, 12))
    if pular_design:
        exigidos.remove(4)
        marcas.pop(4, None)

    ultimo = max((n for n, marcado in marcas.items() if marcado), default=0)
    if not marcas:
        relatorio["inconclusivos"].append("Nenhum checklist de estágios reconhecido em state.md.")
    for n in exigidos:
        if n >= ultimo or marcas.get(n):
            continue
        if n in marcas:
            relatorio["bloqueios"].append(f"Estágio {n} pendente antes do estágio {ultimo} concluído.")
        else:
            relatorio["inconclusivos"].append(f"Estágio {n} ausente antes do estágio {ultimo} concluído.")

    proximo = next((n for n in exigidos if n > ultimo), None) if marcas else None
    parada = re.search(r"(?:^|\s|`)(?:--ate|--until)(?:=|\s+)([\w-]+)\b", flags)
    pausa = None
    if flags_presentes & {"--ate", "--until"}:
        try:
            limite = numero_estagio(parada.group(1).lower() if parada else "(sem valor)")
            if proximo is None or proximo > limite:
                pausa = limite
        except ValueError as erro:
            relatorio["inconclusivos"].append(f"Flag --ate/--until: {erro}.")
    return proximo, pausa, alteracao


def conferir_proximo_passo(estado: str, inconclusivos: list) -> None:
    secoes = list(re.finditer(
        r"^#{2,6}[ \t]+Pr[oó]ximo passo\b([^\n]*)$([\s\S]*?)(?=^#{1,6}[ \t]|\Z)",
        estado, re.I | re.M,
    ))
    if secoes:
        titulo, corpo = secoes[-1].groups()
        passo = "\n".join(p for p in (titulo.lstrip(" \t—–:-").strip(), corpo.strip()) if p)
    else:
        passo = ""
    if not passo or re.fullmatch(r"(?:\.{3}|…|<[^>]+>)", passo):
        inconclusivos.append("state.md sem Próximo passo utilizável para retomar.")


def conferir_onda(pasta: Path, estado: str, relatorio: dict) -> None:
    onda = campo(estado, "Onda atual")
    if not onda:
        return
    numero = re.match(r"(\d+)\b(?:[ \t]+de[ \t]+(\d+)\b)?", onda)
    if numero is None:
        relatorio["inconclusivos"].append("Onda atual em formato não reconhecido em state.md.")
        return
    atual = int(numero.group(1))
    relatorio["onda"] = atual
    if atual < 1 or (numero.group(2) and atual > int(numero.group(2))):
        relatorio["bloqueios"].append("O número da onda atual é incompatível com o total em state.md.")
        return
    try:
        (arquivo, plano), = fechar_onda._ondas_do_plano(pasta, (atual,))
    except (OSError, ValueError) as erro:
        relatorio["inconclusivos"].append(f"Não foi possível ler o plano da onda: {erro}.")
        return
    if plano is None:
        relatorio["bloqueios"].append(f"Onda {atual} não existe no plano ativo {arquivo}.")


def registros(texto_yaml: str, secao: str, chaves: set) -> list[dict]:
    itens = ondas._itens_da_secao(texto_yaml, secao)
    lista_vazia = re.search(rf"^{secao}:[ \t]*\[\][ \t]*(?:#.*)?$", texto_yaml, re.MULTILINE)
    if itens is None or (not itens and not lista_vazia):
        raise ValueError(f"esperava uma lista em {secao}")
    registros_lidos, ids = [], set()
    for numero, linhas in itens:
        campos = ondas._campos(linhas, chaves | {"id"})
        registro = {}
        for chave, (linha, valor, continuacao) in campos.items():
            if continuacao:
                raise ValueError(f"linha {linha}: {chave} deve caber em uma linha")
            registro[chave] = ondas._escalar(valor)
        tid = registro.get("id")
        if not tid or tid in ids:
            raise ValueError(f"linha {numero}: id ausente ou repetido")
        ids.add(tid)
        registros_lidos.append(registro)
    return registros_lidos


def conferir_testes(pasta: Path, relatorio: dict) -> list:
    bloqueios, inconclusivos = relatorio["bloqueios"], relatorio["inconclusivos"]
    plano = registros(texto(pasta / "plano-de-teste.yaml"), "itens", {"tipo", "status", "teste"})
    testes_do_plano = []
    for item in plano:
        tipo, situacao = item.get("tipo"), item.get("status")
        if tipo == "manual":
            continue
        if tipo != "automatizado" or situacao not in {"passou", "aceito", "pendente", "falhou", "bloqueado", "manual"}:
            raise ValueError(f"{item['id']}: tipo ou status do teste não reconhecido")
        if situacao not in {"passou", "aceito"}:
            bloqueios.append(f"Teste automatizado {item['id']} está {situacao}.")
        suite = re.fullmatch(r"suite:\s*(\S.*)", item.get("teste", "").strip(), re.IGNORECASE)
        if suite:
            relatorio["manual"].append(f"Conferir o resultado da suíte de {item['id']}: {suite.group(1)}")
            continue
        caminho = fechar_onda._normal(item.get("teste", "").split("::", 1)[0])
        if (caminho.casefold() in {"", ".", "~", "null"} or caminho.startswith(("/", "<"))
                or ":" in caminho or ".." in caminho.split("/")):
            inconclusivos.append(f"Teste automatizado {item['id']} sem caminho reconhecido em teste:.")
        else:
            testes_do_plano.append(caminho)
    return testes_do_plano


def aceite_com_motivo(tid: str, registrados: str) -> bool:
    """Item, linha de tabela ou título que começa pelo id e diz algo sobre ele. Citar o id no meio de um texto não é aceite."""
    linha = re.search(rf"^[\s|#*`>-]*{re.escape(tid)}(?![\w-])(.*)$", registrados, re.MULTILINE)
    return bool(linha) and len(re.findall(r"[^\W\d_]", linha.group(1))) >= 10


def conferir_seguranca(pasta: Path, alteracao: bool, relatorio: dict) -> None:
    bloqueios = relatorio["bloqueios"]
    seguranca = pasta / "security"
    achados = texto(seguranca / "findings.yaml")
    if re.search(r"^(?:achados|findings):", achados, re.MULTILINE):
        secao = "achados" if re.search(r"^achados:", achados, re.MULTILINE) else "findings"
    elif re.match(r"^\[\s*\](?:\s*#.*)?$", achados.strip()):
        secao, achados = "achados", "achados: []"
    else:
        secao, achados = "achados", "achados:\n" + achados
    triagem = registros(achados, secao, {"severidade", "status", "preexistente"})
    aceites = seguranca / "accepted.md"
    registrados = texto(aceites) if aceites.is_file() else ""
    for item in triagem:
        tid = item["id"]
        severidade = normalizado(item.get("severidade", ""))
        situacao = normalizado(item.get("status", ""))
        if severidade not in {"critica", "alta", "media", "baixa"} or situacao not in {
            "aberto", "falso_positivo", "aceito", "divida", "corrigido",
        }:
            raise ValueError(f"{tid}: severidade ou status não reconhecido")
        if situacao in {"falso_positivo", "corrigido"} or severidade == "baixa":
            continue
        if situacao == "divida" and alteracao and item.get("preexistente", "").lower() == "true":
            continue
        if severidade in {"critica", "alta"} and situacao == "aceito":
            if aceite_com_motivo(tid, registrados):
                relatorio["pendencias"].append(f"Achado {tid} de severidade {severidade} aceito pelo usuário.")
                relatorio["manual"].append(f"Confirmar que o aceite de {tid} em security/accepted.md é decisão do usuário.")
            else:
                bloqueios.append(f"Achado {tid} de severidade {severidade} aceito sem motivo em security/accepted.md.")
        elif severidade in {"critica", "alta"}:
            bloqueios.append(f"Achado {tid} de severidade {severidade} segue sem correção ({situacao}).")
        elif not re.search(rf"(?<![\w-]){re.escape(tid)}(?![\w-])", registrados):
            bloqueios.append(f"Achado médio {tid} sem registro em security/accepted.md.")


NOME_DE_TESTE = re.compile(r"(?:^|[ ._-])(?:tests?|spec)(?:[ ._-]|$)", re.IGNORECASE)
NOME_DE_TESTE_CAMEL = re.compile(r"[a-z0-9](?:Tests?|Spec)$")


def eh_teste(caminho: str) -> bool:
    """Se o nome do arquivo é de teste (`test_x.py`, `x.spec.ts`, `XTests.cs`); apoio e dado de teste ficam de fora."""
    arq = Path(caminho)
    return arq.suffix.lower() in EXTENSOES_TESTE and bool(
        NOME_DE_TESTE.search(arq.stem) or NOME_DE_TESTE_CAMEL.search(arq.stem))


def testes_novos(repo: Path, sha: str, estado: str) -> list:
    """Testes criados depois da trava. Parte do commit dela, porque `Testes travados:` avança a cada aceite."""
    base = re.search(r"base_commit[`:\s]+([0-9a-fA-F]{7,64})\b", estado)
    commit = fechar_onda._git(repo, "log", "-1", "--format=%H", "--grep=^scaffold(8): testes do plano",
                              f"{base.group(1)}..{sha}" if base else sha).strip()
    criados = fechar_onda._git(repo, "diff", "--name-only", "--no-renames", "--diff-filter=A", "-z",
                               commit or sha, "--").split("\0")
    criados += fechar_onda._git(repo, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
    return sorted({c for c in criados if c and eh_teste(c)})


def conferir_trava(pasta: Path, repo: Path, estado: str, testes_do_plano: list, bloqueios: list) -> None:
    sha = fechar_onda.sha_travado(estado)
    if not sha:
        raise ValueError("Testes travados sem commit reconhecido em state.md")
    travados = [linha.split("#", 1)[0] for linha in texto(pasta / "testes-travados.txt").splitlines()]
    cobertos = set(fechar_onda.travados_mudados(testes_do_plano, travados, set()))
    for caminho in sorted(set(testes_do_plano) - cobertos):
        bloqueios.append(f"Teste do plano sem entrada em testes-travados.txt: {caminho}.")
    mudados = fechar_onda._caminhos_diff(repo, sha)
    mudados += fechar_onda._git(repo, "ls-files", "--others", "--exclude-standard", "-z").split("\0")
    for arquivo in fechar_onda.travados_mudados(mudados, travados, set()):
        bloqueios.append(f"Teste travado mudou desde {sha}: {arquivo}.")
    novos = testes_novos(repo, sha, estado)
    na_lista = set(fechar_onda.travados_mudados(novos, travados, set()))
    for arquivo in novos:
        if arquivo not in na_lista and arquivo not in testes_do_plano:
            bloqueios.append(f"Teste criado depois da trava sem entrada em testes-travados.txt: {arquivo}.")


def conferir_mapa(pasta: Path, repo: Path, bloqueios: list) -> None:
    sha = fechar_onda._sha_estado(texto(pasta / "mapa-codigo.md"), "Commit")
    if not sha:
        raise ValueError("mapa-codigo.md sem Commit reconhecido")
    relativo = pasta.relative_to(repo).as_posix() if repo in pasta.parents else None
    caminhos = [".", f":(exclude,literal){relativo}"] if relativo else ["."]
    resultado = fechar_onda._git(repo, "diff", "--name-only", "--no-renames", "-z", sha, "HEAD", "--", *caminhos)
    mudados = [caminho for caminho in resultado.split("\0") if caminho]
    if mudados:
        amostra = ", ".join(mudados[:5])
        bloqueios.append(f"Mapa do código desatualizado desde {sha} ({len(mudados)} caminho(s)): {amostra}.")


def conferir_plano_e_trava(pasta: Path, repo_arg: Path | None, estado: str, relatorio: dict) -> Path | None:
    """Confere o plano de teste e a trava; devolve a raiz Git do projeto, se achada."""
    bloqueios, inconclusivos = relatorio["bloqueios"], relatorio["inconclusivos"]
    testes_do_plano = []
    try:
        testes_do_plano = conferir_testes(pasta, relatorio)
    except (OSError, ValueError) as erro:
        inconclusivos.append(f"plano-de-teste.yaml: {erro}.")
    try:
        repo = Path(fechar_onda._git(repo_arg or Path.cwd(), "rev-parse", "--show-toplevel").strip()).resolve()
    except (OSError, RuntimeError) as erro:
        inconclusivos.append(f"Raiz Git do projeto não verificada: {erro}.")
        return None
    try:
        conferir_trava(pasta, repo, estado, testes_do_plano, bloqueios)
    except (OSError, ValueError, RuntimeError) as erro:
        inconclusivos.append(f"trava dos testes: {erro}.")
    return repo


def conferir_comandos(pasta: Path, bloqueios: list) -> None:
    arquivo = pasta / "security" / "comandos.sh"
    if not arquivo.is_file() or not arquivo.read_bytes().strip():
        bloqueios.append("security/comandos.sh ausente ou vazio: grave os comandos exatos das ferramentas do 9.1.")


def conferir_gate(pasta: Path, repo_arg: Path | None, estado: str, alteracao: bool, relatorio: dict) -> None:
    bloqueios, inconclusivos = relatorio["bloqueios"], relatorio["inconclusivos"]
    relatorio["manual"].extend(MANUAL_GATE)
    repo = conferir_plano_e_trava(pasta, repo_arg, estado, relatorio)
    try:
        conferir_seguranca(pasta, alteracao, relatorio)
    except (OSError, ValueError) as erro:
        inconclusivos.append(f"security/findings.yaml: {erro}.")
    if repo is None:
        return
    try:
        conferir_mapa(pasta, repo, bloqueios)
    except (OSError, ValueError, RuntimeError) as erro:
        inconclusivos.append(f"mapa-codigo.md: {erro}.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("documentos", type=Path)
    subcomandos = parser.add_subparsers(dest="acao", required=True)
    retomar = subcomandos.add_parser("retomar")
    transicao = subcomandos.add_parser("transicao")
    gate = subcomandos.add_parser("gate")
    transicao.add_argument("fechado", type=numero_estagio)
    transicao.add_argument("proximo", type=lambda valor: None if valor == "fim" else numero_estagio(valor))
    for subcomando in (retomar, transicao, gate):
        subcomando.add_argument("--repo", type=Path, help="repositório do código, no modo externo")
    args = parser.parse_args(argv)
    pasta = args.documentos.resolve()
    relatorio = {"proximo_estagio": None, "pausa_ate": None, "onda": None,
                 "bloqueios": [], "inconclusivos": [], "pendencias": [], "manual": []}
    try:
        estado = texto(pasta / "state.md")
    except (OSError, UnicodeError) as erro:
        relatorio["inconclusivos"].append(f"state.md: {erro}.")
    else:
        marcas, inicio_ciclo = ler_checklist(estado, relatorio)
        proximo, pausa, alteracao = ler_estado(estado, marcas, relatorio)
        relatorio.update(proximo_estagio=proximo, pausa_ate=pausa)
        if args.acao == "retomar" and proximo is not None:
            conferir_proximo_passo(estado[inicio_ciclo:], relatorio["inconclusivos"])
        if proximo == 7:
            conferir_onda(pasta, estado, relatorio)
        if args.acao == "transicao" and marcas:
            if not marcas.get(args.fechado) or args.fechado != max((n for n in marcas if marcas[n]), default=0):
                relatorio["bloqueios"].append(f"Estágio {args.fechado} não é o último estágio marcado como concluído.")
            if args.proximo != proximo:
                esperado = proximo if proximo is not None else "fim"
                relatorio["bloqueios"].append(f"Próxima transição esperada: {esperado}.")
            if args.fechado in {8, 9, 10}:
                conferir_plano_e_trava(pasta, args.repo, estado, relatorio)
            if args.fechado == 9:
                conferir_comandos(pasta, relatorio["bloqueios"])
        if args.acao == "gate":
            if marcas and proximo not in {11, None}:
                relatorio["bloqueios"].append(f"Gate fora do estágio 11: próximo estágio é {proximo}.")
            conferir_gate(pasta, args.repo, estado, alteracao, relatorio)

    codigo = 1 if relatorio["bloqueios"] else 2 if relatorio["inconclusivos"] else 3 if relatorio["pendencias"] else 0
    relatorio["status"] = ("ok", "bloqueado", "inconclusivo", "com_pendencias")[codigo]
    print(json.dumps(relatorio, ensure_ascii=True))
    return codigo


if __name__ == "__main__":
    sys.exit(main())
