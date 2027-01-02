"""Testes de skills/molbytes-scaffold/scripts/runlog.py.

    python -m unittest discover tests
"""
import importlib.util
import io
import pathlib
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from datetime import datetime, timezone

RAIZ = pathlib.Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("runlog", RAIZ / "skills" / "molbytes-scaffold" / "scripts" / "runlog.py")
runlog = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(runlog)

T0 = datetime(2026, 11, 7, 14, 5, 54, tzinfo=timezone.utc)
T1 = datetime(2026, 11, 7, 14, 19, 50, tzinfo=timezone.utc)
START = "2026-11-07T14:05:54+00:00 | START | scaffold-implementer | BE-091 | medio/sonnet | orçamento 25\n"


class TestEstagioDoAgente(unittest.TestCase):
    def rodar(self, estado, agente):
        with tempfile.TemporaryDirectory() as pasta:
            if estado is not None:
                pathlib.Path(pasta, "state.md").write_text(estado, encoding="utf-8")
            saida = io.StringIO()
            with redirect_stdout(saida):
                codigo = runlog.main([pasta, "start", agente, "BE-091", "medio/sonnet", "25"])
            log = pathlib.Path(pasta, "runs.log")
            return codigo, saida.getvalue(), log.read_text(encoding="utf-8") if log.exists() else ""

    def test_start_recusa_agente_de_estagio_que_o_state_ainda_nao_abriu(self):
        # O plano do 6 foi aprovado e a onda 1 lançada sem fechar o 6 no state.md:
        # uma sessão limpa retomaria pedindo a aprovação de novo.
        for estado, agente, aberto in (
            ("## Estágios\n- [x] 1 a 5\n- [ ] 6 assign-to-agents\n", "scaffold-implementer", 6),
            ("## Estágios\n- [x] 1 a 3\n- [ ] 4 design\n", "scaffold-planner", 4),
            ("## Estágios\n- [x] 1 a 8\n", "scaffold-reviewer", 9),
            ("## Estágios\n- [x] 1 a 7\n", "molbytes:scaffold-security", 8),
        ):
            with self.subTest(agente=agente):
                codigo, saida, log = self.rodar(estado, agente)
                self.assertEqual(codigo, 1, saida)
                self.assertIn(f"estágio {aberto}", saida)
                self.assertEqual(log, "")

    def test_start_aceita_agente_do_estagio_aberto_ou_posterior(self):
        for estado, agente in (
            ("## Estágios\n- [x] 1 a 6\n", "scaffold-implementer"),
            ("## Estágios\n- [x] 1 a 5\n", "scaffold-router"),
            ("## Estágios\n- [x] 1 a 9\n", "scaffold-implementer"),
            ("## Estágios\n- [x] 1 a 11\n", "scaffold-implementer"),
            ("## Estágios\n- [x] 1\n", "scaffold-architect"),
            ("## Estágios\n- [x] 1 a 2\n", "scaffold-tester"),
            ("Flags: --sem-design\n## Estágios\n- [x] 1 a 3\n", "scaffold-planner"),
            (None, "scaffold-implementer"),
        ):
            with self.subTest(estado=estado, agente=agente):
                codigo, saida, _ = self.rodar(estado, agente)
                self.assertEqual(codigo, 0, saida)

    def test_start_aceita_trabalho_rotulado_com_o_estagio_aberto(self):
        # Correção do protótipo dentro do estágio 4, antes da aprovação.
        with tempfile.TemporaryDirectory() as pasta:
            pathlib.Path(pasta, "state.md").write_text("## Estágios\n- [x] 1 a 3\n", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                codigo = runlog.main([pasta, "start", "scaffold-implementer", "4-fix-design", "medio/sonnet", "25"])
            self.assertEqual(codigo, 0)


class TestTamanhoDoTicketDeCorrecao(unittest.TestCase):
    def rodar(self, ticket_md, agente="scaffold-implementer", ticket="FIX-TP-1"):
        with tempfile.TemporaryDirectory() as pasta:
            if ticket_md is not None:
                d = pathlib.Path(pasta, "tickets")
                d.mkdir()
                (d / f"{ticket}.md").write_text(ticket_md, encoding="utf-8")
            pathlib.Path(pasta, f"reconhecimento-{ticket}.md").write_text("ok", encoding="utf-8")
            saida = io.StringIO()
            with redirect_stdout(saida):
                codigo = runlog.main([pasta, "start", agente, ticket, "medio/sonnet", "25"])
            return codigo, saida.getvalue()

    @staticmethod
    def ticket(n, extra=""):
        itens = ", ".join(f"`src/a{i}.py`" for i in range(n))
        return f"- **id:** FIX-TP-1\n- **arquivos:** {itens}\n  e mais `src/a0.py`\n- **teste:** `pytest`\n{extra}"

    def test_recusa_com_nove_arquivos(self):
        codigo, saida = self.rodar(self.ticket(9))
        self.assertEqual(codigo, 1, saida)
        self.assertIn("lista 9 arquivos", saida)

    def test_aceita_com_oito_arquivos(self):
        codigo, saida = self.rodar(self.ticket(8))
        self.assertEqual(codigo, 0, saida)

    def test_aceita_nove_com_linha_grande(self):
        codigo, saida = self.rodar(self.ticket(9, "- **grande:** um só módulo\n"))
        self.assertEqual(codigo, 0, saida)

    def test_aceita_sem_ticket_ou_fora_do_escopo(self):
        self.assertEqual(self.rodar(None)[0], 0)
        self.assertEqual(self.rodar(self.ticket(9), agente="scaffold-tester")[0], 0)
        self.assertEqual(self.rodar(self.ticket(9), ticket="BE-001")[0], 0)


class TestLinhas(unittest.TestCase):
    def test_start_no_formato(self):
        linha = runlog.linha_start(T0, "scaffold-implementer", "BE-091", "medio/sonnet", "25")
        self.assertEqual(linha, START.strip())

    def test_start_recusa_orcamento_e_nivel_fora_do_formato(self):
        with self.assertRaises(ValueError):
            runlog.linha_start(T0, "scaffold-implementer", "BE-091", "medio/sonnet", "25 min")
        with self.assertRaises(ValueError):
            runlog.linha_start(T0, "scaffold-implementer", "BE-091", "sonnet", "25")

    def test_end_calcula_minutos_pelo_relogio_e_turnos_vao_na_nota(self):
        linha = runlog.linha_end(START, T1, "scaffold-implementer", "BE-091", "ok", tokens="206282", turnos="59")
        self.assertEqual(linha, "2026-11-07T14:19:50+00:00 | END | scaffold-implementer | BE-091 | ok | 14 | 206282 tokens | turnos 59")

    def test_end_tardio_usa_a_duracao_da_plataforma(self):
        # O agente entregou em 13 min e o END só foi gravado 13 h depois: sem a duração
        # medida pela plataforma, a linha saía com 818 min e sujava a calibração.
        tarde = datetime(2026, 11, 8, 3, 30, 0, tzinfo=timezone.utc)
        linha = runlog.linha_end(START, tarde, "scaffold-implementer", "BE-091", "ok", tokens="117753",
                                 turnos="54", duracao_ms="802814")
        self.assertEqual(linha, "2026-11-08T03:30:00+00:00 | END | scaffold-implementer | BE-091 | ok | 13 "
                                "| 117753 tokens | turnos 54; END gravado 791 min depois do fim")
        no_prazo = runlog.linha_end(START, T1, "scaffold-implementer", "BE-091", "ok", duracao_ms="802814")
        self.assertTrue(no_prazo.endswith("| ok | 13 | ? tokens"))

    def test_end_recusa_duracao_maior_que_o_relogio_ou_fora_do_formato(self):
        with self.assertRaisesRegex(ValueError, "maior que o tempo"):
            runlog.linha_end(START, T1, "scaffold-implementer", "BE-091", "ok", duracao_ms=str(40 * 60000))
        with self.assertRaisesRegex(ValueError, "duração"):
            runlog.linha_end(START, T1, "scaffold-implementer", "BE-091", "ok", duracao_ms="13 min")

    def test_end_recusa_status_fora_da_lista(self):
        with self.assertRaises(ValueError):
            runlog.linha_end(START, T1, "scaffold-implementer", "BE-091", "ok (2a corrida)")

    def test_end_sem_start_aberto_nao_grava(self):
        with self.assertRaises(LookupError):
            runlog.linha_end(START, T1, "scaffold-implementer", "BE-092", "ok")
        fechado = START + "2026-11-07T14:19:50+00:00 | END | scaffold-implementer | BE-091 | ok | 14 | ? tokens\n"
        with self.assertRaises(LookupError):
            runlog.linha_end(fechado, T1, "scaffold-implementer", "BE-091", "ok")

    def test_nota_nao_quebra_os_campos(self):
        linha = runlog.linha_end(START, T1, "scaffold-implementer", "BE-091", "parcial",
                                 nota="bateu o limite | VM a meio\ncontinuado")
        self.assertTrue(linha.endswith("| parcial | 14 | ? tokens | bateu o limite / VM a meio continuado"))
        self.assertEqual(len(linha.split("|")), 8)

    def test_abertos_le_o_formato_antigo(self):
        log = (START
               + "2026-11-07T14:06:00+00:00 | START | scaffold-implementer | BE-092 | medio/sonnet | orçamento 15\n"
               + "2026-11-07T14:20:00+00:00 | END | scaffold-implementer | BE-091 | ok | 14 | ? tokens\n")
        self.assertEqual([s["ticket"] for s in runlog.abertos(log)], ["BE-092"])

    def test_end_por_id_fecha_a_tentativa_certa_fora_da_ordem(self):
        inicio1 = runlog.linha_start(T0, "scaffold-implementer", "BE-091", "medio/sonnet", "25", "A-1")
        inicio2 = runlog.linha_start(T1, "scaffold-implementer", "BE-091", "forte/opus", "35", "A-2")
        log = f"{inicio1}\n{inicio2}\n"
        fim = runlog.linha_end(log, T1, "scaffold-implementer", "BE-091", "ok", tentativa="A-1")
        self.assertTrue(fim.endswith("| ok | 14 | ? tokens |  | tentativa A-1"))
        self.assertEqual([s["tentativa"] for s in runlog.abertos(log + fim)], ["A-2"])
        with self.assertRaisesRegex(LookupError, "nenhum START"):
            runlog.linha_end(log, T1, "scaffold-implementer", "BE-092", "ok", tentativa="A-1")

    def test_end_antigo_em_log_misto_fecha_so_start_legado(self):
        novo = runlog.linha_start(T0, "scaffold-implementer", "BE-091", "medio/sonnet", "25", "nova")
        fim = ("2026-11-07T14:20:00+00:00 | END | scaffold-implementer | BE-091 | ok "
               "| 14 | ? tokens | tentativa pode aparecer na nota\n")
        pendentes = runlog.abertos(START + novo + "\n" + fim)
        self.assertEqual([s["tentativa"] for s in pendentes], ["nova"])

    def test_marcador_de_tentativa_invalido_nao_pareia_com_start_legado(self):
        inicio_invalido = START.strip() + " | tentativa erro:1\n"
        fim_invalido = ("2026-11-07T14:20:00+00:00 | END | scaffold-implementer | BE-091 | ok "
                        "| 14 | ? tokens |  | tentativa erro:1\n")
        fim_com_campo_extra = fim_invalido.replace("erro:1", "correto | outro")
        fim_com_marca_invalida = fim_invalido.replace("tentativa erro:1", "Tentativa:abc")
        log = inicio_invalido + START + fim_invalido + fim_com_campo_extra + fim_com_marca_invalida
        self.assertEqual([s["linha"] for s in runlog.abertos(log)], [2])


class TestComando(unittest.TestCase):
    def rodar(self, *args):
        saida = io.StringIO()
        with redirect_stdout(saida):
            codigo = runlog.main(list(args))
        return codigo, saida.getvalue()

    def test_start_end_e_abertos_no_arquivo(self):
        with tempfile.TemporaryDirectory() as pasta:
            self.assertEqual(self.rodar(pasta, "start", "scaffold-planner", "estágio 5", "medio/sonnet", "15")[0], 0)
            codigo, texto = self.rodar(pasta, "abertos")
            self.assertEqual(codigo, 0)
            self.assertIn("estágio 5 | scaffold-planner | medio/sonnet", texto)
            self.assertEqual(self.rodar(pasta, "end", "scaffold-planner", "estágio 5", "ok", "--tokens", "120000")[0], 0)
            linhas = (pathlib.Path(pasta) / "runs.log").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(linhas), 2)
            self.assertRegex(linhas[1], r"\| END \| scaffold-planner \| estágio 5 \| ok \| \d+ "
                                       r"\| 120000 tokens \|  \| tentativa [a-f0-9]{32}$")
            inicio, fim = runlog.ler("\n".join(linhas))
            self.assertEqual(inicio["tentativa"], fim["tentativa"])
            self.assertEqual(self.rodar(pasta, "abertos")[1], "")

    def test_end_com_duracao_no_comando(self):
        with tempfile.TemporaryDirectory() as pasta:
            self.rodar(pasta, "start", "scaffold-planner", "estágio 5", "medio/sonnet", "15")
            codigo, texto = self.rodar(pasta, "end", "scaffold-planner", "estágio 5", "ok", "--tokens", "9",
                                       "--duracao-ms", "0")
            self.assertEqual(codigo, 0, texto)
            ultima = (pathlib.Path(pasta) / "runs.log").read_text(encoding="utf-8").splitlines()[-1]
            self.assertIn("| ok | 0 | 9 tokens |", ultima)

    def test_erro_nao_grava(self):
        with tempfile.TemporaryDirectory() as pasta:
            codigo, texto = self.rodar(pasta, "end", "scaffold-planner", "estágio 5", "ok", "--sem-tokens")
            self.assertEqual(codigo, 1)
            self.assertIn("Nada gravado", texto)
            self.assertFalse((pathlib.Path(pasta) / "runs.log").exists())

    def test_end_pede_tokens_ou_sem_tokens(self):
        with tempfile.TemporaryDirectory() as pasta:
            self.rodar(pasta, "start", "scaffold-planner", "estágio 5", "medio/sonnet", "15")
            codigo, texto = self.rodar(pasta, "end", "scaffold-planner", "estágio 5", "ok")
            self.assertEqual(codigo, 1)
            self.assertIn("--sem-tokens", texto)
            self.assertEqual(self.rodar(pasta, "end", "scaffold-planner", "estágio 5", "ok", "--tokens", "9",
                                        "--sem-tokens")[0], 1)
            self.assertEqual(self.rodar(pasta, "end", "scaffold-planner", "estágio 5", "ok", "--sem-tokens")[0], 0)
            ultima = (pathlib.Path(pasta) / "runs.log").read_text(encoding="utf-8").splitlines()[-1]
            self.assertRegex(ultima, r"\| \? tokens \|  \| tentativa [a-f0-9]{32}$")

    def test_end_ambiguo_nao_grava_e_lista_ids_para_retomar(self):
        with tempfile.TemporaryDirectory() as pasta:
            start = (pasta, "start", "scaffold-planner", "estágio 5", "medio/sonnet", "15")
            end = (pasta, "end", "scaffold-planner", "estágio 5", "ok", "--sem-tokens")
            arquivo = pathlib.Path(pasta) / "runs.log"
            self.assertEqual(self.rodar(*start, "--id", "A-1")[0], 0)
            self.assertEqual(self.rodar(*start, "--id", "A-2")[0], 0)
            antes = arquivo.read_bytes()
            codigo, aviso = self.rodar(*end)
            self.assertEqual(codigo, 1)
            self.assertIn("--id", aviso)
            self.assertEqual(arquivo.read_bytes(), antes)
            self.assertEqual(self.rodar(*end, "--id", "A-2")[0], 0)
            _, abertos = self.rodar(pasta, "abertos")
            self.assertIn("tentativa A-1", abertos)
            self.assertNotIn("tentativa A-2", abertos)
            self.assertEqual(self.rodar(*start, "--id", "A-2")[0], 1)

    def test_start_com_id_invalido_nao_cria_log(self):
        with tempfile.TemporaryDirectory() as pasta:
            codigo, aviso = self.rodar(pasta, "start", "scaffold-planner", "estágio 5",
                                      "medio/sonnet", "15", "--id", "ruim|outro campo")
            self.assertEqual(codigo, 1)
            self.assertIn("Nada gravado", aviso)
            self.assertFalse((pathlib.Path(pasta) / "runs.log").exists())

    def test_escritas_paralelas_nao_repetem_o_mesmo_start_nem_end(self):
        with tempfile.TemporaryDirectory() as pasta, ThreadPoolExecutor(max_workers=6) as grupo:
            arquivo = pathlib.Path(pasta) / "runs.log"

            def rodar_em_processo(argumentos):
                return subprocess.run([sys.executable, "-B", _spec.origin, pasta, *argumentos],
                                      capture_output=True, text=True, encoding="utf-8", timeout=30)

            start = ("start", "scaffold-planner", "estágio 5", "medio/sonnet", "15", "--id", "unica")
            end = ("end", "scaffold-planner", "estágio 5", "ok", "--sem-tokens", "--id", "unica")
            for comando in (start, end):
                codigos = [r.returncode for r in grupo.map(rodar_em_processo, [comando] * 6)]
                self.assertEqual(sorted(codigos), [0, 1, 1, 1, 1, 1])
            linhas = runlog.ler(arquivo.read_text(encoding="utf-8"))
            self.assertEqual([(l["tipo"], l["tentativa"]) for l in linhas], [("START", "unica"), ("END", "unica")])


class TestTokensDepois(unittest.TestCase):
    """Em segundo plano, o relatório chega antes do aviso de término, que traz o total."""

    def rodar(self, *args):
        saida = io.StringIO()
        with redirect_stdout(saida):
            codigo = runlog.main(list(args))
        return codigo, saida.getvalue()

    def preparar(self, pasta):
        for tid in ("A-1", "A-2"):
            self.rodar(pasta, "start", "scaffold-planner", "estágio 5", "medio/sonnet", "15", "--id", tid)
        self.rodar(pasta, "end", "scaffold-planner", "estágio 5", "ok", "--sem-tokens", "--id", "A-1", "--nota", "x")
        self.rodar(pasta, "end", "scaffold-planner", "estágio 5", "ok", "--sem-tokens", "--id", "A-2")
        return pathlib.Path(pasta) / "runs.log"

    def test_completa_o_end_da_tentativa_nas_duas_ordens(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = self.preparar(pasta)
            antes = arquivo.read_text(encoding="utf-8").splitlines()
            codigo, texto = self.rodar(pasta, "tokens", "--id", "A-2", "48211")
            self.assertEqual(codigo, 0, texto)
            codigo, texto = self.rodar(pasta, "tokens", "9000", "--id", "A-1")
            self.assertEqual(codigo, 0, texto)
            depois = arquivo.read_text(encoding="utf-8").splitlines()
            self.assertEqual(depois[:2], antes[:2])
            self.assertEqual(depois[2], antes[2].replace("| ? tokens |", "| 9000 tokens |"))
            self.assertEqual(depois[3], antes[3].replace("| ? tokens |", "| 48211 tokens |"))
            self.assertTrue(depois[2].endswith("| 9000 tokens | x | tentativa A-1"))
            self.assertEqual(runlog.abertos("\n".join(depois)), [])

    def test_recusa_sem_end_com_numero_ou_n_invalido(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = self.preparar(pasta)
            self.rodar(pasta, "start", "scaffold-planner", "estágio 5", "medio/sonnet", "15", "--id", "A-3")
            self.assertEqual(self.rodar(pasta, "tokens", "--id", "A-2", "10")[0], 0)
            antes = arquivo.read_bytes()
            for args, trecho in ((("--id", "A-3", "10"), "nenhum END"),
                                 (("--id", "A-9", "10"), "nenhum END"),
                                 (("--id", "A-2", "11"), "já tem 10 tokens"),
                                 (("--id", "A-1", "12k"), "inteiro"),
                                 (("--id", "A-1", "-5"), "inteiro")):
                with self.subTest(args=args):
                    codigo, texto = self.rodar(pasta, "tokens", *args)
                    self.assertEqual(codigo, 1, texto)
                    self.assertIn(trecho, texto)
                    self.assertEqual(arquivo.read_bytes(), antes)
            self.assertEqual(self.rodar(pasta, "tokens", "10")[0], 2)


class TestMapaDiff(unittest.TestCase):
    """Atualização do mapa sem a lista do diff: o architect não tem shell e decidia por pistas."""

    def rodar(self, pasta, agente="scaffold-architect", ticket="MAPA-11"):
        saida = io.StringIO()
        with redirect_stdout(saida):
            codigo = runlog.main([pasta, "start", agente, ticket, "medio/sonnet", "20"])
        return codigo, saida.getvalue()

    def mapa(self, pasta, texto="# Mapa\n\nCommit: abc1234\n"):
        (pathlib.Path(pasta) / "mapa-codigo.md").write_text(texto, encoding="utf-8")

    def test_recusa_mapa_com_commit_sem_diff(self):
        for agente in ("scaffold-architect", "molbytes:scaffold-architect"):
            for diff in (None, "", "  \n"):
                with self.subTest(agente=agente, diff=diff), tempfile.TemporaryDirectory() as pasta:
                    self.mapa(pasta)
                    if diff is not None:
                        (pathlib.Path(pasta) / "mapa-diff.txt").write_text(diff, encoding="utf-8")
                    codigo, saida = self.rodar(pasta, agente)
                    self.assertEqual(codigo, 1, saida)
                    self.assertIn("mapa-diff.txt", saida)
                    self.assertFalse((pathlib.Path(pasta) / "runs.log").exists())

    def test_aceita_com_diff_mapa_novo_ou_outro_ticket(self):
        with tempfile.TemporaryDirectory() as pasta:
            self.mapa(pasta)
            (pathlib.Path(pasta) / "mapa-diff.txt").write_text("M\tsrc/a.py\n", encoding="utf-8")
            self.assertEqual(self.rodar(pasta)[0], 0)
        with tempfile.TemporaryDirectory() as pasta:
            self.assertEqual(self.rodar(pasta, ticket="MAPA")[0], 0)
        with tempfile.TemporaryDirectory() as pasta:
            self.mapa(pasta, "# Mapa\n\n- **Commit:** abc1234\n")
            self.assertEqual(self.rodar(pasta, ticket="RECON-1")[0], 0)
            self.assertEqual(self.rodar(pasta, agente="scaffold-reviewer", ticket="MAPA")[0], 0)


class TestReconhecimento(unittest.TestCase):
    """Ticket de correção sem reconhecimento: numa execução real, trazia afirmações erradas sobre o código."""

    def rodar(self, pasta, agente="scaffold-implementer", ticket="FIX-REVIEW-3"):
        saida = io.StringIO()
        with redirect_stdout(saida):
            codigo = runlog.main([pasta, "start", agente, ticket, "medio/sonnet", "25"])
        return codigo, saida.getvalue()

    def ticket(self, pasta, texto, ticket="FIX-REVIEW-3"):
        (pathlib.Path(pasta) / "tickets").mkdir(exist_ok=True)
        (pathlib.Path(pasta) / "tickets" / f"{ticket}.md").write_text(texto, encoding="utf-8")

    def test_recusa_fix_sem_reconhecimento(self):
        for agente in ("scaffold-implementer", "molbytes:scaffold-implementer"):
            for texto in (None, "- **origem:** revisão\n", "- **reconhecimento:** dispensado\n",
                          "- **reconhecimento:** dispensado: \n", "reconhecimento: pendente\n"):
                with self.subTest(agente=agente, texto=texto), tempfile.TemporaryDirectory() as pasta:
                    if texto is not None:
                        self.ticket(pasta, texto)
                    codigo, saida = self.rodar(pasta, agente)
                    self.assertEqual(codigo, 1, saida)
                    self.assertIn("reconhecimento-FIX-REVIEW-3.md", saida)
                    self.assertIn("**reconhecimento:** dispensado: <motivo>", saida)
                    self.assertFalse((pathlib.Path(pasta) / "runs.log").exists())

    def test_aceita_arquivo_de_reconhecimento_na_pasta_ou_subpasta(self):
        for relativo in ("reconhecimento-FIX-REVIEW-3.md", "r5/reconhecimento-FIX-REVIEW-3.md"):
            with self.subTest(relativo=relativo), tempfile.TemporaryDirectory() as pasta:
                arquivo = pathlib.Path(pasta) / relativo
                arquivo.parent.mkdir(parents=True, exist_ok=True)
                arquivo.write_text("# Reconhecimento\n", encoding="utf-8")
                self.assertEqual(self.rodar(pasta)[0], 0)

    def test_aceita_campo_com_caminho_ou_dispensa_com_motivo(self):
        for texto in ("- **reconhecimento:** .project/reconhecimento-FIX-REVIEW-2.md\n",
                      "**Reconhecimento**: `docs/rec.md`\n",
                      "- reconhecimento: dispensado: causa provada pelo teste test_x que falha\n",
                      "- **reconhecimento:** Dispensado — saída do build vista no log\n"):
            with self.subTest(texto=texto), tempfile.TemporaryDirectory() as pasta:
                self.ticket(pasta, "- **id:** FIX-REVIEW-3\n" + texto)
                codigo, saida = self.rodar(pasta)
                self.assertEqual(codigo, 0, saida)

    def test_nao_muda_tickets_do_estagio_5_seguranca_nem_outros_agentes(self):
        for agente, ticket in (("scaffold-implementer", "BE-001"), ("scaffold-implementer", "SECURITY-002"),
                               ("scaffold-architect", "FIX-REVIEW-3")):
            with self.subTest(agente=agente, ticket=ticket), tempfile.TemporaryDirectory() as pasta:
                self.assertEqual(self.rodar(pasta, agente, ticket)[0], 0)


class TestTravadosDaCorrecao(unittest.TestCase):
    """Correção que parava no meio por um teste travado que ninguém tinha liberado."""

    def rodar(self, texto, agente="scaffold-implementer", ticket="SECURITY-002", travados=True):
        saida = io.StringIO()
        with tempfile.TemporaryDirectory() as pasta:
            raiz = pathlib.Path(pasta)
            if travados:
                (raiz / "testes-travados.txt").write_text("tests/test_a.py\n", encoding="utf-8")
            (raiz / f"reconhecimento-{ticket}.md").write_text("ok", encoding="utf-8")
            if texto is not None:
                (raiz / "tickets").mkdir()
                (raiz / "tickets" / f"{ticket}.md").write_text(texto, encoding="utf-8")
            with redirect_stdout(saida):
                codigo = runlog.main([pasta, "start", agente, ticket, "medio/sonnet", "25"])
            return codigo, saida.getvalue(), (raiz / "runs.log").exists()

    def test_recusa_sem_os_campos_preenchidos(self):
        for texto, falta in ((None, "`muda:` nem `travados:`"),
                             ("- **muda:** `Pedido.Total`\n- **teste:** `pytest`\n", "`travados:`"),
                             ("- **travados:** nenhum impede a correção\n", "`muda:`"),
                             ("- **muda:** nada\n- **travados:**\n- **teste:** `pytest`\n", "`travados:`"),
                             ("- **muda:** nada\n- **travados:** pendente\n", "`travados:`")):
            for ticket in ("SECURITY-002", "FIX-REVIEW-3"):
                with self.subTest(texto=texto, ticket=ticket):
                    codigo, saida, gravou = self.rodar(texto, ticket=ticket)
                    self.assertEqual(codigo, 1, saida)
                    self.assertIn(f"não tem {falta} em", saida)
                    self.assertFalse(gravou)

    def test_aceita_campos_na_linha_ou_em_lista(self):
        for texto in ("- **muda:** nada\n- **travados:** nenhum impede a correção\n",
                      "- muda: []\n- travados: nenhum impede a correção\n",
                      "**Muda**: `a.b`\n**Travados**: `tests/test_a.py` (linha 4)\n",
                      "- **muda:**\n  - `Pedido.Total`\n- **travados:**\n  - `tests/test_a.py`: só o total\n"):
            with self.subTest(texto=texto):
                codigo, saida, _ = self.rodar(texto)
                self.assertEqual(codigo, 0, saida)

    def test_nao_muda_sem_travados_outro_ticket_ou_outro_agente(self):
        self.assertEqual(self.rodar(None, travados=False)[0], 0)
        self.assertEqual(self.rodar(None, ticket="BE-001")[0], 0)
        self.assertEqual(self.rodar(None, agente="scaffold-security")[0], 0)


class Fable(unittest.TestCase):
    """Modelo mais caro só com o sim do usuário, ticket a ticket."""

    def rodar(self, estado, nivel="forte/fable", ticket="BE-001"):
        saida = io.StringIO()
        with tempfile.TemporaryDirectory() as pasta:
            if estado is not None:
                pathlib.Path(pasta, "state.md").write_text(estado, encoding="utf-8")
            with redirect_stdout(saida):
                codigo = runlog.main([pasta, "start", "scaffold-tester", ticket, nivel, "25"])
            return codigo, saida.getvalue(), pathlib.Path(pasta, "runs.log").exists()

    def test_recusa_sem_autorizacao_do_ticket(self):
        for estado in (None, "", "Fable autorizado: BE-0011, BE-002\n", "Fable: BE-001\n"):
            for nivel in ("forte/fable", "forte/claude-fable-5-2"):
                with self.subTest(estado=estado, nivel=nivel):
                    codigo, saida, gravou = self.rodar(estado, nivel)
                    self.assertEqual(codigo, 1, saida)
                    self.assertIn("Fable autorizado: BE-001", saida)
                    self.assertFalse(gravou)

    def test_aceita_ticket_autorizado_e_outros_modelos(self):
        self.assertEqual(self.rodar("Fable autorizado: BE-002, BE-001 (2026-12-29)\n")[0], 0)
        self.assertEqual(self.rodar(None, "forte/opus")[0], 0)

    def test_modelo_exato_vai_na_nota_do_end(self):
        with tempfile.TemporaryDirectory() as pasta, redirect_stdout(io.StringIO()):
            runlog.main([pasta, "start", "scaffold-tester", "BE-001", "forte/opus", "25", "--id", "a1"])
            codigo = runlog.main([pasta, "end", "scaffold-tester", "BE-001", "ok", "--tokens", "10", "--id", "a1",
                                  "--modelo", "claude-opus-5-6", "--nota", "suíte verde"])
            texto = pathlib.Path(pasta, "runs.log").read_text(encoding="utf-8")
        self.assertEqual(codigo, 0)
        self.assertIn("| 10 tokens | modelo claude-opus-5-6; suíte verde | tentativa a1", texto)


if __name__ == "__main__":
    unittest.main()
