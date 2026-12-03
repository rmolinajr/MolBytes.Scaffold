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


if __name__ == "__main__":
    unittest.main()
