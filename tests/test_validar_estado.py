"""Validação do estado e conferências reproduzíveis do gate em um Git temporário."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "molbytes-scaffold" / "scripts" / "validar-estado.py"


class Validador(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.raiz = Path(pasta.name)
        self.repo = self.raiz / "codigo"
        self.repo.mkdir()
        self.docs = self.repo / ".project"
        self.docs.mkdir()

    def gravar(self, nome, conteudo):
        arquivo = self.docs / nome
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_text(conteudo, encoding="utf-8")

    def verificar(self, *args, codigo=0, cwd=None):
        cmd = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(SCRIPT), str(self.docs), *args],
            cwd=cwd or self.repo,
            encoding="utf-8", capture_output=True,
        )
        self.assertEqual(cmd.returncode, codigo, cmd.stdout + cmd.stderr)
        resultado = json.loads(cmd.stdout)
        self.assertEqual(resultado["status"], ("ok", "bloqueado", "inconclusivo", "com_pendencias")[codigo])
        return resultado

    def git(self, *args):
        cmd = subprocess.run(["git", *args], cwd=self.repo, capture_output=True, encoding="utf-8")
        self.assertEqual(cmd.returncode, 0, cmd.stderr)
        return cmd.stdout.strip()

    def preparar_gate(self, externo=False):
        if externo:
            self.docs = self.raiz / "documentos"
        self.git("init", "-q")
        self.git("config", "user.name", "Scaffold Test")
        self.git("config", "user.email", "test@example.invalid")
        (self.repo / "código.py").write_text("valor = 1\n", encoding="utf-8")
        (self.repo / "test cálculo.py").write_text("valor = 1\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "Código original")
        base = self.git("rev-parse", "HEAD")
        self.gravar("state.md", f"Modo: alteração (base_commit {base})\nTestes travados: {base}\n"
                                "## Estágios\n- [x] 1 a 10\n- [ ] 11 final\n")
        self.gravar("testes-travados.txt", "test cálculo.py\n")
        self.gravar("plano-de-teste.yaml", "itens:\n  - id: TP-001\n    tipo: automatizado\n    status: passou\n"
                                         "    teste: test cálculo.py::test_total\n"
                                         "  - id: TP-002\n    tipo: manual\n    status: pendente\n")
        self.gravar("security/findings.yaml", "[]\n")
        self.gravar("mapa-codigo.md", f"# Mapa do código\n\nCommit: {base}\n")

    def test_retomar_estado_compacto_com_design_pulado_e_pausa(self):
        self.gravar("state.md", "Flags: --sem-design --ate to-tickets\n\n## Estágios\n"
                                "- [x] **1 a 3** · [x] 5 tickets · [ ] 6 assign-to-agents\n\n"
                                "## Pendências\n- [ ] 2 verificações manuais\n\n"
                                "## Próximo passo\nComeçar o estágio 6.\n")
        retomada = self.verificar("retomar")
        self.assertEqual(retomada["proximo_estagio"], 6)
        self.assertEqual(retomada["pausa_ate"], 5)
        self.verificar("transicao", "tickets", "6")
        resultado = self.verificar("transicao", "5", "7", codigo=1)
        self.assertIn("Próxima transição esperada: 6.", resultado["bloqueios"])

    def test_pequeno_legado_sem_marcador_de_design(self):
        self.gravar("state.md", "Modo: alteração (base_commit 1234567)\nFlags: --pequeno\n- [x] 1 a 3\n")
        self.verificar("transicao", "3", "5")

    def test_pequeno_ignora_o_marcador_do_design_pulado(self):
        for marca in (" ", "x"):
            with self.subTest(marca=marca):
                self.gravar("state.md", "Modo: alteração\nFlags: --pequeno\n## Estágios\n"
                            f"- [x] 1 a 3\n- [{marca}] 4 pulado\n- [ ] 5 tickets\n")
                self.verificar("transicao", "3", "5")

    def test_retomar_bloqueia_marcas_contraditorias_no_mesmo_checklist(self):
        self.gravar("state.md", "## Estágios\n- [x] 1 a 3\n- [ ] 2\n\n## Próximo passo\nRever a spec.\n")
        resultado = self.verificar("retomar", codigo=1)
        self.assertIn("Estágio 2 tem marcas contraditórias no checklist.", resultado["bloqueios"])

    def test_retomar_e_validar_transicao_no_ciclo_mais_recente(self):
        ciclos = (
            "### Ciclo R4a\n- [x] 5 a 11\n### Ciclo R4b\n- [x] 5 a 6\n",
            "## R4a\n- [x] 5 a 11\n## R4b\n- [x] 5 a 6\n- [ ] 7 implement\n",
            "- [x] 5 a 11 (R4a) · [x] 5 a 6 (r4b) · [ ] 7 implement (R4b)\n",
        )
        for ciclo in ciclos:
            with self.subTest(ciclo=ciclo):
                self.gravar("state.md", f"## Estágios\n- [x] 1 a 4\n{ciclo}"
                                        "\n## Próximo passo\nRode a próxima onda.\n")
                self.assertEqual(self.verificar("retomar")["proximo_estagio"], 7)
                self.verificar("transicao", "6", "7")

    def test_ciclo_subdividido_vale_o_mais_novo_pelo_nome(self):
        # Um ciclo dividido (R5b1, R5b2) e o fechamento do anterior gravado depois do
        # primeiro item do novo: vale o mais novo pelo nome, não o último no arquivo.
        self.gravar("state.md", "## Estágios\n- [x] 1 a 4\n- [x] 5 a 11 R5a\n- [x] 5 a 10 R5b1\n"
                                "- [x] 5 tickets R5b2 — 38\n- [x] 11 final R5b1 — gate\n"
                                "\n## Próximo passo\nR5b2 — estágio 6.\n")
        self.assertEqual(self.verificar("retomar")["proximo_estagio"], 6)
        self.verificar("transicao", "5", "6")

    def test_retomar_exige_proximo_passo_do_ciclo_atual(self):
        estado = ("## Estágios\n- [x] 1 a 4\n### Ciclo R4a\n- [x] 5 a 11\n"
                  "### Próximo passo\nEncerrar o ciclo.\n### Ciclo R4b\n- [x] 5 a 6\n")
        self.gravar("state.md", estado)
        retomada = self.verificar("retomar", codigo=2)
        self.assertEqual(retomada["proximo_estagio"], 7)
        self.gravar("state.md", estado + "### Próximo passo — Iniciar a implementação\n")
        self.verificar("retomar")

    def test_retomar_pede_conferencia_sem_proximo_passo_utilizavel(self):
        for passo in ("", "\n## Próximo passo\n<preencher aqui>\n"):
            with self.subTest(passo=passo):
                self.gravar("state.md", f"## Estágios\n- [x] 1\n- [ ] 2\n{passo}")
                resultado = self.verificar("retomar", codigo=2)
                self.assertEqual(resultado["proximo_estagio"], 2)
                self.assertIn("state.md sem Próximo passo utilizável para retomar.", resultado["inconclusivos"])

    def test_retomar_bloqueia_estagio_pendente_antes_de_concluido(self):
        self.gravar("state.md", "## Estágios\n- [x] 1\n- [ ] 2\n- [x] 3\n")
        resultado = self.verificar("retomar", codigo=1)
        self.assertIn("Estágio 2 pendente antes do estágio 3 concluído.", resultado["bloqueios"])

    def test_estado_antigo_com_apenas_ultimo_marcador_pede_conferencia(self):
        self.gravar("state.md", "- [x] 11 final\n")
        resultado = self.verificar("retomar", codigo=2)
        self.assertIsNone(resultado["proximo_estagio"])
        self.assertTrue(resultado["inconclusivos"])

    def test_retomar_onda_respeita_fronteira_do_replano(self):
        self.gravar("state.md", "- [x] 1 a 6\n- [ ] 7 implement\n\nOnda atual: 3 de 4\n\n"
                    "## Próximo passo\nRetomar a onda 3.\n")
        ondas = [{"onda": n, "tickets": [{"id": f"BE-{n:03}"}]} for n in range(1, 4)]
        self.gravar("agent-map.json", json.dumps({"ondas": ondas}))
        self.assertEqual(self.verificar("retomar")["onda"], 3)
        self.gravar("ondas-replano.json", json.dumps({"a_partir": 3, "ondas": [{"onda": 4, "tickets": []}]}))
        resultado = self.verificar("retomar", codigo=1)
        self.assertIn("Onda 3 não existe no plano ativo ondas-replano.json.", resultado["bloqueios"])

    def test_gate_aceita_item_manual_e_diff_apenas_de_documentacao(self):
        self.preparar_gate()
        self.git("add", ".project")
        self.git("commit", "-qm", "Documentos do pipeline")
        resultado = self.verificar("gate")
        self.assertEqual(resultado["proximo_estagio"], 11)
        self.assertTrue(resultado["manual"])

    def test_gate_bloqueia_mapa_desatualizado_e_teste_travado_renomeado(self):
        self.preparar_gate()
        self.git("mv", "test cálculo.py", "test outra coisa.py")
        self.git("commit", "-qm", "Mudança sem atualizar mapa ou trava")
        resultado = self.verificar("gate", codigo=1)
        self.assertTrue(any("Teste travado mudou" in r and "test cálculo.py" in r for r in resultado["bloqueios"]))
        self.assertTrue(any("Mapa do código desatualizado" in r for r in resultado["bloqueios"]))

    def test_gate_confere_repositorio_do_codigo_com_documentos_externos(self):
        self.preparar_gate(externo=True)
        self.verificar("gate", "--repo", str(self.repo), cwd=self.docs)
        (self.repo / "código.py").write_text("valor = 2\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "Alteração do código")
        self.verificar("gate", "--repo", str(self.repo), cwd=self.docs, codigo=1)

    def test_gate_bloqueia_testes_nao_passados_e_achados_sem_aceite(self):
        self.preparar_gate()
        self.gravar("plano-de-teste.yaml", "itens:\n- id: TP-003\n  tipo: automatizado\n  status: falhou\n")
        self.gravar("security/findings.yaml", "- id: SECURITY-001\n  severidade: crítica\n  status: aberto\n"
                                             "- id: SECURITY-002\n  severidade: media\n  status: aceito\n")
        self.gravar("security/accepted.md", "SECURITY-0020: registro de outro achado.\n")
        resultado = self.verificar("gate", codigo=1)
        for identificador in ("TP-003", "SECURITY-001", "SECURITY-002"):
            self.assertTrue(any(identificador in r for r in resultado["bloqueios"]))

    def test_gate_aceite_registrado_e_divida_preexistente(self):
        self.preparar_gate()
        self.gravar("security/findings.yaml", "- id: SECURITY-001\n  severidade: média\n  status: aberto\n"
                                             "- id: SECURITY-002\n  severidade: alta\n  status: divida\n  preexistente: true\n")
        self.gravar("security/accepted.md", "- SECURITY-001: usuário aceitou em ambiente isolado.\n")
        self.verificar("gate")

    def test_gate_critico_ou_alto_aceito_com_motivo_termina_com_pendencias(self):
        self.preparar_gate()
        for registro in ("| Achado | Severidade | Risco |\n|---|---|---|\n| SECURITY-001 | alta | já existia, card próprio |\n",
                         "- SECURITY-001: usuário aceitou, já existia antes.\n",
                         "## SECURITY-001 (crítica) - leitura sem login\n\nAceito em 2026-01-02.\n"):
            for severidade in ("crítica", "alta"):
                with self.subTest(registro=registro, severidade=severidade):
                    self.gravar("security/findings.yaml", f"- id: SECURITY-001\n  severidade: {severidade}\n  status: aceito\n")
                    self.gravar("security/accepted.md", registro)
                    resultado = self.verificar("gate", codigo=3)
                    self.assertEqual(resultado["bloqueios"], [])
                    self.assertIn("SECURITY-001", resultado["pendencias"][0])
                    self.assertTrue(any("aceite de SECURITY-001" in m for m in resultado["manual"]))

    def test_gate_critico_ou_alto_sem_aceite_valido_continua_bloqueado(self):
        self.preparar_gate()
        for status, registro in (("aceito", ""), ("aceito", "- SECURITY-001\n"), ("aceito", "- SECURITY-0010: outro achado aceito.\n"),
                                 ("aceito", "Decidido corrigir: SECURITY-001 e o que vier depois.\n"),
                                 ("aberto", "- SECURITY-001: usuário aceitou, já existia antes.\n"),
                                 ("divida", "- SECURITY-001: usuário aceitou, já existia antes.\n")):
            with self.subTest(status=status, registro=registro):
                self.gravar("security/findings.yaml", f"- id: SECURITY-001\n  severidade: alta\n  status: {status}\n")
                self.gravar("security/accepted.md", registro)
                self.assertIn("SECURITY-001", self.verificar("gate", codigo=1)["bloqueios"][0])

    def test_gate_bloqueia_teste_conhecido_ausente_da_trava(self):
        self.preparar_gate()
        self.gravar("testes-travados.txt", "")
        resultado = self.verificar("gate", codigo=1)
        self.assertIn("Teste do plano sem entrada em testes-travados.txt: test cálculo.py.", resultado["bloqueios"])

    def test_gate_sem_caminho_de_teste_legado_fica_inconclusivo(self):
        self.preparar_gate()
        self.gravar("plano-de-teste.yaml", "itens:\n- id: TP-001\n  tipo: automatizado\n  status: passou\n")
        resultado = self.verificar("gate", codigo=2)
        self.assertTrue(any("TP-001" in r for r in resultado["inconclusivos"]))

    def test_gate_evidencia_ilegivel_nao_vira_resultado_positivo(self):
        self.preparar_gate()
        self.gravar("plano-de-teste.yaml", "itens:\n  # Lista ainda não gerada.\n")
        self.gravar("security/findings.yaml", "# Relatório ainda não gerado.\n")
        resultado = self.verificar("gate", codigo=2)
        self.assertEqual(len(resultado["inconclusivos"]), 2)

    def fechar_ate(self, estagio):
        estado = self.docs / "state.md"
        conteudo = estado.read_text(encoding="utf-8")
        estado.write_text(conteudo.replace("1 a 10", f"1 a {estagio}"), encoding="utf-8")

    def test_transicao_do_8_ao_10_confere_o_plano_e_a_trava(self):
        for estagio in (8, 9, 10):
            with self.subTest(estagio=estagio):
                self.setUp()
                self.preparar_gate()
                self.fechar_ate(estagio)
                self.gravar("security/comandos.sh", "docker run --rm scanner:1.0\n")
                passo = ("transicao", str(estagio), str(estagio + 1))
                self.verificar(*passo)
                (self.repo / "test cálculo.py").write_text("valor = 2\n", encoding="utf-8")
                resultado = self.verificar(*passo, codigo=1)
                self.assertTrue(any("Teste travado mudou" in r for r in resultado["bloqueios"]))
                self.gravar("testes-travados.txt", "")
                resultado = self.verificar(*passo, codigo=1)
                self.assertTrue(any("sem entrada em testes-travados.txt" in r for r in resultado["bloqueios"]))

    def test_teste_criado_por_correcao_precisa_entrar_na_trava(self):
        self.preparar_gate()
        self.fechar_ate(10)
        self.git("commit", "-q", "--allow-empty", "-m", "scaffold(8): testes do plano")
        (self.repo / "test_correcao.py").write_text("valor = 1\n", encoding="utf-8")
        (self.repo / "ClassTestData.cs").write_text("class ClassTestData {}\n", encoding="utf-8")
        passo = ("transicao", "10", "11")
        aviso = "Teste criado depois da trava sem entrada em testes-travados.txt: test_correcao.py."
        self.assertEqual(self.verificar(*passo, codigo=1)["bloqueios"], [aviso])
        # Avançar `Testes travados:` para o commit da correção não esconde o teste.
        self.git("add", "test_correcao.py", "ClassTestData.cs")
        self.git("commit", "-qm", "fix REVIEW-1")
        estado = self.docs / "state.md"
        base = self.git("rev-parse", "HEAD~2")
        estado.write_text(estado.read_text(encoding="utf-8").replace(
            f"Testes travados: {base}", f"Testes travados: {self.git('rev-parse', 'HEAD')}"), encoding="utf-8")
        self.assertEqual(self.verificar(*passo, codigo=1)["bloqueios"], [aviso])
        self.gravar("testes-travados.txt", "test cálculo.py\ntest_correcao.py\n")
        self.verificar(*passo)

    def test_transicao_confere_o_codigo_com_documentos_externos(self):
        self.preparar_gate(externo=True)
        self.fechar_ate(8)
        self.verificar("transicao", "8", "9", "--repo", str(self.repo), cwd=self.docs)

    def test_transicao_do_9_exige_os_comandos_das_ferramentas(self):
        self.preparar_gate()
        self.fechar_ate(9)
        for conteudo in (None, " \n"):
            with self.subTest(conteudo=conteudo):
                if conteudo is not None:
                    self.gravar("security/comandos.sh", conteudo)
                resultado = self.verificar("transicao", "9", "10", codigo=1)
                self.assertTrue(any("security/comandos.sh" in r for r in resultado["bloqueios"]))

    def test_item_de_suite_inteira_vai_para_a_conferencia_manual(self):
        self.preparar_gate()
        plano = ("itens:\n  - id: TP-001\n    tipo: automatizado\n    status: {}\n"
                 "    teste: \"suite: {}\"\n")
        self.gravar("plano-de-teste.yaml", plano.format("passou", "pytest tests -q"))
        resultado = self.verificar("gate")
        self.assertIn("Conferir o resultado da suíte de TP-001: pytest tests -q", resultado["manual"])
        self.gravar("plano-de-teste.yaml", plano.format("falhou", "pytest tests -q"))
        self.verificar("gate", codigo=1)
        self.gravar("plano-de-teste.yaml", plano.format("passou", ""))
        self.verificar("gate", codigo=2)

    def test_gate_bloqueado_fora_do_estagio_11(self):
        self.preparar_gate()
        estado = self.docs / "state.md"
        estado.write_text(estado.read_text(encoding="utf-8").replace("1 a 10", "1 a 8"), encoding="utf-8")
        resultado = self.verificar("gate", codigo=1)
        self.assertIn("Gate fora do estágio 11: próximo estágio é 9.", resultado["bloqueios"])


if __name__ == "__main__":
    unittest.main()
