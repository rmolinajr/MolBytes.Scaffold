"""Testes travados que um ticket quebra sem listar (molbytes.scaffold, estágio 6).

O estágio 5 pede ao planner que meça os testes dos símbolos que cada ticket
muda e ponha em `testes_alterados` os travados que vão mudar. Em muitas
rodadas reais essa medição foi pulada: o travado só aparecia quebrado no
estágio 7, sem o sim do usuário. Este script faz a medição grossa antes da
pausa de aprovação. Só biblioteca padrão do Python 3.8+.

    python travados-afetados.py <documentos> [--repo PASTA]

Lê `tickets.yaml` e `testes-travados.txt` (um caminho de teste por linha,
relativo à raiz do projeto; `#` começa comentário). Para cada ticket, tira os
nomes de tipo dos `arquivos` de código que já existem (nome do arquivo sem a
extensão; arquivo marcado `NOVO`, que não existe ou sem extensão de código
fica de fora), procura cada nome como palavra inteira nos travados e lista os
travados que citam algum deles e não estão em `testes_alterados` do ticket.

Cada achado vai ao usuário na pausa: entra em `testes_alterados` (com o
motivo) ou é descartado com motivo. É aviso, não bloqueio das ondas.

Código de saída: 0 sem achados; 1 com achados; 2 uso errado ou arquivo que
falta. `--repo`: raiz do projeto (padrão: a do git da pasta atual, ou a pasta
atual sem git).
"""
from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
from pathlib import Path

_spec = importlib.util.spec_from_file_location("fechar_onda", Path(__file__).with_name("fechar-onda.py"))
fechar_onda = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fechar_onda)
ondas = fechar_onda.ondas

EXTENSOES = {".py", ".cs", ".vb", ".fs", ".java", ".kt", ".kts", ".scala", ".go", ".rs", ".rb", ".php",
             ".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".vue", ".svelte", ".swift", ".m", ".mm",
             ".c", ".h", ".cc", ".cpp", ".hpp", ".dart", ".ex", ".exs", ".clj", ".lua", ".sql", ".xaml"}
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


def ler_travados(texto: str) -> list:
    caminhos = []
    for linha in texto.splitlines():
        caminho = fechar_onda._normal(linha.split("#", 1)[0])
        if caminho and caminho not in caminhos:
            caminhos.append(caminho)
    return caminhos


def afetados(indice: list, travados: list, repo: Path) -> dict:
    """id -> [(travado, [nomes citados])] dos travados fora de `testes_alterados`."""
    textos = {}
    for caminho in travados:
        arq = repo / caminho
        if arq.is_file():
            textos[caminho] = arq.read_text(encoding="utf-8", errors="replace")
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
            citados = [n for n, p in padroes.items() if p.search(texto)]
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
    uso = "uso: python travados-afetados.py <documentos> [--repo PASTA]"
    repo_arg, soltos, i = None, [], 0
    while i < len(args):
        if args[i] == "--repo" and i + 1 < len(args):
            repo_arg, i = args[i + 1], i + 2
        else:
            soltos.append(args[i])
            i += 1
    if len(soltos) != 1:
        print(uso)
        return 2
    pasta = Path(soltos[0])
    repo = Path(repo_arg) if repo_arg else _repo_padrao()
    indice_arq, travados_arq = pasta / "tickets.yaml", pasta / "testes-travados.txt"
    if not indice_arq.exists():
        print(f"erro: {indice_arq} não existe")
        return 2
    if not repo.is_dir():
        print(f"erro: {repo} não é uma pasta (use --repo)")
        return 2
    if not travados_arq.exists():
        print("sem testes-travados.txt: nenhum teste travado a conferir")
        return 0
    try:
        indice = ondas.ler_indice(indice_arq.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as erro:
        print(f"erro: {indice_arq}: {erro}")
        return 2
    travados = ler_travados(travados_arq.read_text(encoding="utf-8-sig"))
    faltam = [c for c in travados if not (repo / c).is_file()]
    achados = afetados(indice, travados, repo)
    if faltam:
        print(f"aviso: {len(faltam)} travado(s) não achado(s) em {repo}: {', '.join(faltam[:5])}"
              + (" ..." if len(faltam) > 5 else ""))
    if not achados:
        print("nenhum teste travado cita os tipos de um ticket fora de `testes_alterados`")
        return 0
    total = sum(len(v) for v in achados.values())
    for tid, lista in achados.items():
        print(f"{tid}: {len(lista)} travado(s) citam tipos do ticket e não estão em `testes_alterados`")
        for caminho, nomes in lista:
            print(f"  {caminho} ({', '.join(nomes)})")
    print(f"{total} achado(s) em {len(achados)} ticket(s). Mostre cada um ao usuário: entra em "
          "`testes_alterados` com o motivo ou é descartado com motivo.")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
