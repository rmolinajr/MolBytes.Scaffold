"""Testes travados que um ticket quebra sem listar (molbytes.scaffold, estágio 6).

O estágio 5 pede ao planner que meça os testes dos símbolos que cada ticket
muda e ponha em `testes_alterados` os travados que vão mudar. Em muitas
rodadas reais essa medição foi pulada: o travado só aparecia quebrado no
estágio 7, sem o sim do usuário. Este script faz a medição grossa antes da
pausa de aprovação. Só biblioteca padrão do Python 3.8+.

    python travados-afetados.py <documentos> [--repo PASTA]
    python travados-afetados.py <documentos> --correcoes FIX-REVIEW-1 SECURITY-002 ... [--repo PASTA]

Lê `tickets.yaml` e `testes-travados.txt` (um caminho de teste por linha,
relativo à raiz do projeto; `#` começa comentário). Para cada ticket, tira os
nomes de tipo dos `arquivos` de código que já existem (nome do arquivo sem a
extensão; arquivo marcado `NOVO`, que não existe ou sem extensão de código
fica de fora), procura cada nome como palavra inteira nos travados e lista os
travados que citam algum deles e não estão em `testes_alterados` do ticket.

O nome do tipo é uma medida grossa. O campo `muda` do ticket diz o que ele
remove, renomeia ou altera (assinatura, valor, contagem): símbolo, `Tipo.Membro`,
chave de tradução, nome de coluna. Cada nome é procurado como palavra inteira,
também dentro de texto (chave lida pelo nome, `nameof`, dublê de interface):
- nos travados fora de `testes_alterados`, listados antes dos achados por tipo;
- nos outros arquivos do git fora de `arquivos`: chamador sem ticket, ou de
  outro ticket (a regra compartilhada precisa de um dono). Nome citado em
  arquivos demais sai como contagem; os travados saem sempre todos.
Ticket com código existente e sem o campo `muda` vira aviso; `muda: []` diz
que nada do que existe muda.

Cada achado vai ao usuário na pausa: entra em `testes_alterados` (com o
motivo) ou é descartado com motivo. É aviso, não bloqueio das ondas.

Com `--correcoes`, mede os tickets de correção (`<documentos>/tickets/<id>.md`)
em vez do `tickets.yaml`, antes de lançar o lote: os caminhos em crase dos
campos `arquivos`, `muda` e `testes_alterados`. Em rodadas reais, a correção
parava no meio porque um travado exigia o defeito, e cada uma virava uma
pergunta separada ao usuário.

Código de saída: 0 sem achados; 1 com achados; 2 uso errado ou arquivo que
falta. `--repo`: raiz do projeto (padrão: a do git da pasta atual, ou a pasta
atual sem git).
"""
from __future__ import annotations

import fnmatch
import importlib.util
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

_spec = importlib.util.spec_from_file_location("fechar_onda", Path(__file__).with_name("fechar-onda.py"))
fechar_onda = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fechar_onda)
ondas = fechar_onda.ondas

EXTENSOES = {".py", ".cs", ".vb", ".fs", ".java", ".kt", ".kts", ".scala", ".go", ".rs", ".rb", ".php",
             ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".vue", ".svelte", ".swift", ".m", ".mm",
             ".c", ".h", ".cc", ".cpp", ".hpp", ".dart", ".ex", ".exs", ".clj", ".lua", ".sql", ".xaml"}
# Onde se procura chamador, além de código: telas, recursos e configuração. `.json` e `.html`
# ficam de fora: em projeto real são quase sempre gerados (cache, relatório).
EXTENSOES_CHAMADOR = EXTENSOES | {".razor", ".cshtml", ".resx", ".yaml", ".yml", ".xml", ".sh", ".ps1"}
# Nome citado em mais arquivos que isto é genérico: sai a contagem, não a lista.
LIMITE_POR_NOME = 25
# Nomes que aparecem em quase todo teste e só fariam ruído.
GENERICOS = {"__init__", "index", "main", "mod", "lib", "util", "utils", "conftest", "setup", "program"}


def caminho_arquivo(item: str) -> str | None:
    """O caminho de um item de `arquivos`, ou None se é arquivo novo."""
    item = item.strip()
    texto = re.split(r"\s+#|\s+\(|\s+[—–-]\s|:\s", item, maxsplit=1)[0]
    # A marca fica fora do caminho (`x.cs (NOVO)`, `NOVO: x.cs`): `Novo.cs` é um nome de tipo.
    if re.match(r"novo\s*[:—–-]?\s", item, re.I) or re.search(r"(?<![A-Za-z])novo(?![A-Za-z])", item[len(texto):], re.I):
        return None
    return fechar_onda._normal(texto) or None


def nomes_de_tipo(arquivos: list, repo: Path) -> list:
    """Nomes de tipo (arquivo sem extensão) dos arquivos de código que já existem."""
    nomes = []
    for item in arquivos:
        caminho = caminho_arquivo(item)
        if not caminho:
            continue
        arq = Path(caminho)
        if arq.suffix.lower() not in EXTENSOES or not (repo / caminho).is_file():
            continue
        nome = arq.name
        while Path(nome).suffix.lower() in EXTENSOES:      # `Tela.xaml.cs` -> `Tela`
            nome = nome[: -len(Path(nome).suffix)]
        if len(nome) >= 3 and nome.lower() not in GENERICOS and nome not in nomes:
            nomes.append(nome)
    return nomes


def nomes_que_mudam(ticket: dict) -> list:
    """Os nomes de `muda`, sem o motivo (`Nome: motivo`)."""
    nomes = [re.split(r":\s|\s", i.strip().strip("`"), maxsplit=1)[0].strip("`") for i in ticket["muda"] or []]
    return [n for n in dict.fromkeys(nomes) if n]


def citados(nomes: list, texto: str) -> list:
    """Os nomes que o texto cita como palavra inteira; `Tipo.Membro` pede as duas partes."""
    return [n for n in nomes
            if all(p in texto and re.search(rf"(?<![\w$]){re.escape(p)}(?![\w$])", texto)
                   for p in n.split(".") if p)]


def arquivos_do_repo(repo: Path) -> list | None:
    """Arquivos do git (inclusive novos, sem os ignorados), ou None sem git."""
    try:
        feito = subprocess.run(["git", "-C", str(repo), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                               capture_output=True)
    except OSError:
        return None
    return sorted(set(feito.stdout.decode("utf-8", "replace").split("\0")) - {""}) if feito.returncode == 0 else None


def ler_textos(caminhos: list, repo: Path) -> dict:
    return {c: (repo / c).read_text(encoding="utf-8", errors="replace") for c in caminhos if (repo / c).is_file()}


def travados_pelo_nome(indice: list, textos: dict) -> dict:
    """id -> [(travado, [nomes de `muda`])] dos travados fora de `testes_alterados`."""
    achados = {}
    for ticket in indice:
        nomes = nomes_que_mudam(ticket)
        liberados = {fechar_onda.caminho_teste(i) for i in ticket["testes_alterados"]}
        lista = [(c, citados(nomes, t)) for c, t in textos.items() if c not in liberados]
        if any(n for _, n in lista):
            achados[ticket["id"]] = [(c, n) for c, n in lista if n]
    return achados


def _cobre(arquivos: list, caminho: str) -> bool:
    """Se `arquivos` (arquivo, pasta ou padrão com `*`) inclui o caminho."""
    return ondas.conflitam(arquivos, [caminho]) or any(fnmatch.fnmatchcase(caminho, a) for a in arquivos if "*" in a)


def chamadores(indice: list, textos: dict) -> dict:
    """id -> [(arquivo, [nomes de `muda`], [outros tickets do arquivo])] fora de `arquivos`."""
    donos = {t["id"]: [c for c in map(caminho_arquivo, t["arquivos"]) if c] for t in indice}
    achados = {}
    for ticket in indice:
        nomes = nomes_que_mudam(ticket)
        for caminho, texto in textos.items() if nomes else ():
            nomes_citados = citados(nomes, texto)
            if not nomes_citados or _cobre(donos[ticket["id"]], caminho):
                continue
            outros = [tid for tid, seus in donos.items() if _cobre(seus, caminho)]
            achados.setdefault(ticket["id"], []).append((caminho, nomes_citados, outros))
    return achados


def ler_correcao(pasta: Path, tid: str) -> dict:
    """O ticket de correção no formato do índice: itens em crase de `arquivos`, `muda` e `testes_alterados`."""
    campos, atual = {}, None
    for linha in (pasta / "tickets" / f"{tid}.md").read_text(encoding="utf-8-sig").splitlines():
        campo = re.match(r"\s*(?:[-*+]\s+)?\*\*([^*:]+):?\*\*\s*:?|\s*(?:[-*+]\s+)?(arquivos|muda|testes_alterados)\s*:",
                         linha, re.I)
        if campo or re.match(r"\s*#", linha):
            atual = (campo[1] or campo[2]).strip().lower() if campo else None
        if atual:
            campos.setdefault(atual, []).extend(re.findall(r"`([^`]+)`", linha))
    if not campos.get("arquivos"):
        raise ValueError(f"{tid}: campo `arquivos` sem caminho em crase")
    return {"id": tid, "arquivos": campos["arquivos"], "muda": campos.get("muda"),
            "testes_alterados": campos.get("testes_alterados", [])}


def ler_travados(texto: str) -> list:
    caminhos = []
    for linha in texto.splitlines():
        caminho = fechar_onda._normal(linha.split("#", 1)[0])
        if caminho and caminho not in caminhos:
            caminhos.append(caminho)
    return caminhos


def afetados(indice: list, travados: list, repo: Path, textos: dict | None = None) -> dict:
    """id -> [(travado, [nomes citados])] dos travados fora de `testes_alterados`."""
    textos = ler_textos(travados, repo) if textos is None else textos
    achados = {}
    for ticket in indice:
        nomes = nomes_de_tipo(ticket["arquivos"], repo)
        if not nomes:
            continue
        liberados = {fechar_onda.caminho_teste(i) for i in ticket["testes_alterados"]}
        padroes = {n: re.compile(rf"(?<![\w$]){re.escape(n)}(?![\w$])") for n in nomes}
        for caminho, texto in textos.items():
            if caminho in liberados:
                continue
            citados = [n for n, p in padroes.items() if n in texto and p.search(texto)]
            if citados:
                achados.setdefault(ticket["id"], []).append((caminho, citados))
    return achados


def _repo_padrao() -> Path:
    try:
        feito = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    except OSError:
        return Path.cwd()
    return Path(feito.stdout.strip()) if feito.returncode == 0 and feito.stdout.strip() else Path.cwd()


def main(args: list) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    uso = "uso: python travados-afetados.py <documentos> [--correcoes ID ...] [--repo PASTA]"
    repo_arg, correcoes, soltos, i = None, None, [], 0
    while i < len(args):
        if args[i] == "--repo" and i + 1 < len(args):
            repo_arg, i = args[i + 1], i + 2
        elif args[i] == "--correcoes":
            correcoes, i = [], i + 1
            while i < len(args) and not args[i].startswith("--"):
                correcoes.append(args[i])
                i += 1
        else:
            soltos.append(args[i])
            i += 1
    if len(soltos) != 1 or correcoes == []:
        print(uso)
        return 2
    pasta = Path(soltos[0])
    repo = Path(repo_arg) if repo_arg else _repo_padrao()
    indice_arq, travados_arq = pasta / "tickets.yaml", pasta / "testes-travados.txt"
    if correcoes is None and not indice_arq.exists():
        print(f"erro: {indice_arq} não existe")
        return 2
    if not repo.is_dir():
        print(f"erro: {repo} não é uma pasta (use --repo)")
        return 2
    if not travados_arq.exists():
        print("sem testes-travados.txt: nenhum teste travado a conferir")
        return 0
    try:
        indice = ([ler_correcao(pasta, tid) for tid in dict.fromkeys(correcoes)] if correcoes
                  else ondas.ler_indice(indice_arq.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError) as erro:
        print(f"erro: {pasta / 'tickets' if correcoes else indice_arq}: {erro}")
        return 2
    travados = ler_travados(travados_arq.read_text(encoding="utf-8-sig"))
    faltam = [c for c in travados if not (repo / c).is_file()]
    textos = ler_textos(travados, repo)
    pelo_nome = travados_pelo_nome(indice, textos)
    achados = {}
    for tid, lista in afetados(indice, travados, repo, textos).items():
        vistos = {c for c, _ in pelo_nome.get(tid, [])}
        if [c for c, _ in lista if c not in vistos]:
            achados[tid] = [(c, n) for c, n in lista if c not in vistos]
    do_repo, fora = arquivos_do_repo(repo), {}
    if do_repo is None:
        print("aviso: sem git, chamadores não conferidos")
    elif any(t["muda"] for t in indice):
        testes = {*travados, *(fechar_onda.caminho_teste(i) for t in indice for i in t["testes_alterados"])}
        docs = pasta.resolve()
        fora = chamadores(indice, ler_textos(
            [c for c in do_repo if Path(c).suffix.lower() in EXTENSOES_CHAMADOR and c not in testes
             and not re.search(r"(^|/)\.[^/]+/", c) and docs not in (repo / c).resolve().parents], repo))
    sem_muda = [t["id"] for t in indice if t["muda"] is None and nomes_de_tipo(t["arquivos"], repo)]
    if sem_muda:
        print(f"aviso: {len(sem_muda)} ticket(s) sem `muda`, medidos só pelo nome do tipo: {', '.join(sem_muda)}")
    if faltam:
        print(f"aviso: {len(faltam)} travado(s) não achado(s) em {repo}: {', '.join(faltam[:5])}"
              + (" ..." if len(faltam) > 5 else ""))
    if not (achados or pelo_nome or fora):
        print("nenhum teste travado cita os tipos de um ticket fora de `testes_alterados`")
        return 0
    for tid, lista in pelo_nome.items():
        print(f"{tid}: {len(lista)} travado(s) citam o que o ticket muda e não estão em `testes_alterados`")
        for caminho, nomes in lista:
            print(f"  {caminho} ({', '.join(nomes)})")
    for tid, lista in fora.items():
        print(f"{tid}: {len(lista)} arquivo(s) fora de `arquivos` citam o que o ticket muda")
        vezes = Counter(n for _, nomes, _ in lista for n in nomes)
        demais = {n: v for n, v in vezes.items() if v > LIMITE_POR_NOME}
        for nome, total in demais.items():
            print(f"  `{nome}` é citado em {total} arquivos: troque por um nome mais exato em `muda` (`Tipo.Membro`) "
                  "ou confirme que os chamadores não mudam")
        for caminho, nomes, outros in lista:
            nomes = [n for n in nomes if n not in demais]
            if not nomes:
                continue
            print(f"  {caminho} ({', '.join(nomes)})" + (f", também em {', '.join(outros)}" if outros else ""))
    if fora:
        print("Cada arquivo acima entra em `arquivos` de um ticket ou é descartado com motivo.")
    if not (achados or pelo_nome):
        return 1
    total = sum(len(v) for grupo in (achados, pelo_nome) for v in grupo.values())
    for tid, lista in achados.items():
        print(f"{tid}: {len(lista)} travado(s) citam tipos do ticket e não estão em `testes_alterados`")
        for caminho, nomes in lista:
            print(f"  {caminho} ({', '.join(nomes)})")
    if correcoes:
        print(f"{total} achado(s) em {len({*achados, *pelo_nome})} correção(ões). Leia cada travado: só o que exige o "
              "comportamento a corrigir vai ao usuário, todos numa pergunta só, antes de lançar o lote.")
        return 1
    print(f"{total} achado(s) em {len({*achados, *pelo_nome})} ticket(s). Mostre cada um ao usuário: entra em "
          "`testes_alterados` com o motivo ou é descartado com motivo.")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
