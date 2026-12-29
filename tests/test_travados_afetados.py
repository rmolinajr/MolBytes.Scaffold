"""Testes de skills/molbytes-scaffold/scripts/travados-afetados.py.

    python -m unittest discover tests
"""
import importlib.util
import io
import pathlib
import subprocess
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout

RAIZ = pathlib.Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "travados_afetados", RAIZ / "skills" / "molbytes-scaffold" / "scripts" / "travados-afetados.py")
ta = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ta)

INDICE = """\
tickets:
- id: BE-001
  area: backend
  depende_de: []
  arquivos: [src/Estoque/EstoqueService.cs, src/Estoque/Catalogo.cs, src/Estoque/]
  testes_alterados:
    - "tests/CatalogoTests.cs: o estoque passa a contar a reserva"
- id: BE-002
  area: backend
  depende_de: []
  arquivos: [src/Estoque/Extrato.cs (NOVO), src/Estoque/Novo.cs, src/Estoque/Inexistente.cs, src/Views/Tela.xaml.cs]
- id: BE-003
  area: backend
  depende_de: []
  arquivos: [src/Estoque/index.ts, README.md]
"""

TRAVADOS = """\
# base travada no estágio 7
tests/CatalogoTests.cs
tests/EstoqueServiceTests.cs
tests/OutroTests.cs
tests/TelaTests.cs
tests/Sumido.cs
"""


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = pathlib.Path(self._tmp.name)
        self.docs = self.repo / ".project"
        self.docs.mkdir()
        (self.docs / "tickets.yaml").write_text(INDICE, encoding="utf-8")
        (self.docs / "testes-travados.txt").write_text(TRAVADOS, encoding="utf-8")
        arquivos = {
            "src/Estoque/EstoqueService.cs": "class EstoqueService {}",
            "src/Estoque/Catalogo.cs": "class Catalogo {}",
            "src/Estoque/Novo.cs": "class Novo {}",
            "src/Views/Tela.xaml.cs": "class Tela {}",
            "src/Estoque/index.ts": "export {}",
            "tests/CatalogoTests.cs": "var l = new Catalogo(); var s = new EstoqueService();",
            "tests/EstoqueServiceTests.cs": "var s = new EstoqueService();",
            "tests/OutroTests.cs": "var x = new CatalogoExtra(); // EstoqueServiceFake",
            "tests/TelaTests.cs": "var t = new Tela(); var n = new Novo(); import x from './index';",
        }
        for caminho, texto in arquivos.items():
            arq = self.repo / caminho
            arq.parent.mkdir(parents=True, exist_ok=True)
            arq.write_text(texto, encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def rodar(self, *extra):
        saida = io.StringIO()
        with redirect_stdout(saida):
            codigo = ta.main([str(self.docs), "--repo", str(self.repo), *extra])
        return codigo, saida.getvalue()


class TravadosAfetados(Base):
    def test_nomes_de_tipo_ignoram_novo_inexistente_sem_extensao_e_generico(self):
        self.assertEqual(ta.nomes_de_tipo(["src/Estoque/EstoqueService.cs", "src/Estoque/", "README.md"], self.repo),
                         ["EstoqueService"])
        self.assertEqual(ta.nomes_de_tipo(["src/Estoque/Extrato.cs (NOVO)", "src/Estoque/Novo.cs",
                                           "src/Estoque/Inexistente.cs", "src/Views/Tela.xaml.cs"], self.repo),
                         ["Novo", "Tela"])
        self.assertEqual(ta.nomes_de_tipo(["src/Estoque/index.ts"], self.repo), [])

    def test_marca_de_novo_fica_fora_do_caminho(self):
        self.assertIsNone(ta.caminho_arquivo("NOVO: src/Estoque/Catalogo.cs"))
        self.assertIsNone(ta.caminho_arquivo("src/Estoque/Catalogo.cs  # novo"))
        self.assertEqual(ta.caminho_arquivo("Novo.cs"), "Novo.cs")
        self.assertEqual(ta.caminho_arquivo("./src/Estoque/Catalogo.cs: muda o preço"), "src/Estoque/Catalogo.cs")

    def test_lista_travado_que_cita_o_tipo_e_nao_esta_em_testes_alterados(self):
        indice = ta.ondas.ler_indice(INDICE)
        travados = ta.ler_travados(TRAVADOS)
        achados = ta.afetados(indice, travados, self.repo)
        # BE-001: CatalogoTests está em testes_alterados (com motivo); OutroTests só cita nomes parecidos.
        self.assertEqual(achados["BE-001"], [("tests/EstoqueServiceTests.cs", ["EstoqueService"])])
        self.assertEqual(achados["BE-002"], [("tests/TelaTests.cs", ["Novo", "Tela"])])
        self.assertNotIn("BE-003", achados)

    def test_linha_de_comando_sai_1_com_achados_e_0_sem(self):
        codigo, texto = self.rodar()
        self.assertEqual(codigo, 1, texto)
        self.assertIn("BE-001: 1 travado(s)", texto)
        self.assertIn("  tests/EstoqueServiceTests.cs (EstoqueService)", texto)
        self.assertIn("tests/Sumido.cs", texto)           # travado que não existe vira aviso
        self.assertIn("2 achado(s) em 2 ticket(s)", texto)

        indice = INDICE.replace('    - "tests/CatalogoTests.cs: o estoque passa a contar a reserva"\n',
                                '    - "tests/CatalogoTests.cs: o estoque passa a contar a reserva"\n'
                                '    - tests/EstoqueServiceTests.cs\n')
        indice = indice.replace("src/Views/Tela.xaml.cs]", "src/Views/Tela.xaml.cs]\n  testes_alterados: "
                                                          "[tests/TelaTests.cs]")
        (self.docs / "tickets.yaml").write_text(indice, encoding="utf-8")
        codigo, texto = self.rodar()
        self.assertEqual(codigo, 0, texto)

    def test_sem_travados_nada_a_conferir_e_sem_indice_erro_de_uso(self):
        (self.docs / "testes-travados.txt").unlink()
        self.assertEqual(self.rodar()[0], 0)
        (self.docs / "tickets.yaml").unlink()
        self.assertEqual(self.rodar()[0], 2)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(ta.main([]), 2)


class BaseMuda(Base):
    """`muda:` do ticket: nomes que ele remove, renomeia ou altera."""

    INDICE = """\
tickets:
- id: BE-001
  area: backend
  arquivos: [src/Textos.resx, src/IPorta.cs]
  muda: ["Titulo_Antigo: sai", IPorta.Enviar]
  testes_alterados: ["tests/LiberadoTests.cs: lista de chaves"]
- id: BE-002
  area: backend
  arquivos: [src/Tela/]
  muda: []
"""

    def setUp(self):
        super().setUp()
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        self.gravar(".project/tickets.yaml", self.INDICE)
        self.gravar(".project/testes-travados.txt",
                    "tests/ChavesTests.cs\ntests/FakePorta.cs\ntests/LiberadoTests.cs\ntests/ParecidoTests.cs\n")
        self.gravar("src/Textos.resx", '<data name="Titulo_Antigo"/>')
        self.gravar("src/IPorta.cs", "interface IPorta { void Enviar(); }")
        self.gravar("tests/ChavesTests.cs", 'var c = new[] { "Titulo_Antigo" };')
        self.gravar("tests/FakePorta.cs", "class FakePorta : IPorta { public void Enviar() {} }")
        self.gravar("tests/LiberadoTests.cs", '"Titulo_Antigo"')
        self.gravar("tests/ParecidoTests.cs", '"Titulo_Antigo2"; correio.Enviar();')

    def gravar(self, caminho, texto):
        arq = self.repo / caminho
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text(texto, encoding="utf-8")


class NomesQueMudam(BaseMuda):
    def test_travado_que_le_pelo_nome_em_texto_ou_dublê_e_achado(self):
        codigo, texto = self.rodar()
        self.assertEqual(codigo, 1, texto)
        self.assertIn("BE-001: 2 travado(s) citam o que o ticket muda", texto)
        self.assertIn("  tests/ChavesTests.cs (Titulo_Antigo)", texto)
        self.assertIn("  tests/FakePorta.cs (IPorta.Enviar)", texto)

    def test_nome_parecido_membro_sem_o_tipo_e_liberado_ficam_de_fora(self):
        texto = self.rodar()[1]
        self.assertNotIn("ParecidoTests", texto)
        self.assertNotIn("LiberadoTests", texto)

    def test_travado_achado_pelo_nome_nao_se_repete_na_lista_por_tipo(self):
        self.assertEqual(self.rodar()[1].count("tests/FakePorta.cs"), 1)

    def test_chamador_de_producao_fora_de_arquivos_e_achado(self):
        self.gravar("src/Menu.cs", 'Textos.Get("Titulo_Antigo")')
        codigo, texto = self.rodar()
        self.assertEqual(codigo, 1, texto)
        self.assertIn("BE-001: 1 arquivo(s) fora de `arquivos` citam o que o ticket muda", texto)
        self.assertIn("  src/Menu.cs (Titulo_Antigo)", texto)
        self.assertNotIn("  src/Textos.resx", texto)            # está em `arquivos`

    def test_arquivo_coberto_por_padrao_em_arquivos_nao_e_chamador(self):
        self.gravar(".project/tickets.yaml", self.INDICE.replace("src/Textos.resx", "src/Textos*.resx (7)"))
        self.gravar("src/Textos.de.resx", '<data name="Titulo_Antigo"/>')
        self.assertNotIn("fora de `arquivos`", self.rodar()[1])

    def test_chamador_que_e_de_outro_ticket_diz_qual(self):
        self.gravar("src/Tela/Inicio.razor", "@Textos.Titulo_Antigo")
        self.assertIn("  src/Tela/Inicio.razor (Titulo_Antigo), também em BE-002", self.rodar()[1])

    def test_documentos_da_rodada_e_arquivo_ignorado_nao_sao_chamadores(self):
        self.gravar(".gitignore", "gerado/\n")
        self.gravar("gerado/Copia.cs", "Titulo_Antigo")
        self.gravar(".project/notas.cs", "Titulo_Antigo")
        self.assertNotIn("fora de `arquivos`", self.rodar()[1])

    def test_ticket_com_codigo_existente_sem_muda_vira_aviso(self):
        self.gravar(".project/tickets.yaml", self.INDICE.replace('  muda: ["Titulo_Antigo: sai", IPorta.Enviar]\n', ""))
        texto = self.rodar()[1]
        self.assertIn("aviso: 1 ticket(s) sem `muda`, medidos só pelo nome do tipo: BE-001", texto)
        self.assertNotIn("BE-002", texto)                       # `muda: []` é resposta

    def test_sem_git_avisa_que_nao_procurou_chamadores(self):
        original = ta.arquivos_do_repo
        ta.arquivos_do_repo = lambda repo: None
        try:
            self.assertIn("aviso: sem git, chamadores não conferidos", self.rodar()[1])
        finally:
            ta.arquivos_do_repo = original


class Correcoes(Base):
    """`--correcoes`: tickets de correção medidos antes de lançar o lote."""

    def correcao(self, tid, texto):
        arq = self.docs / "tickets" / f"{tid}.md"
        arq.parent.mkdir(exist_ok=True)
        arq.write_text(texto, encoding="utf-8")

    def rodar_correcoes(self, *ids):
        saida = io.StringIO()
        with redirect_stdout(saida):
            codigo = ta.main([str(self.docs), "--correcoes", *ids, "--repo", str(self.repo)])
        return codigo, saida.getvalue()

    def test_mede_o_lote_sem_o_tickets_yaml(self):
        (self.docs / "tickets.yaml").unlink()
        self.correcao("FIX-REVIEW-1", "- **id:** FIX-REVIEW-1\n- **arquivos:**\n  - `src/Estoque/EstoqueService.cs`\n"
                                      "- **testes_alterados:** `tests/CatalogoTests.cs` (aprovado)\n"
                                      "- **teste:** `src/Views/Tela.xaml.cs`\n")
        self.correcao("SECURITY-002", "- **arquivos:** `src/Views/Tela.xaml.cs`\n- **muda:** `Tela`\n")
        codigo, texto = self.rodar_correcoes("FIX-REVIEW-1", "SECURITY-002")
        self.assertEqual(codigo, 1, texto)
        self.assertIn("  tests/EstoqueServiceTests.cs (EstoqueService)", texto)
        self.assertIn("  tests/TelaTests.cs (Tela)", texto)
        self.assertNotIn("tests/CatalogoTests.cs", texto)
        self.assertIn("2 achado(s) em 2 correção(ões)", texto)
        self.assertIn("numa pergunta só", texto)

    def test_sem_achado_sem_arquivos_e_sem_ticket(self):
        self.correcao("FIX-1", "- **arquivos:** `README.md`\n")
        self.correcao("FIX-2", "- **problema:** nada\n")
        self.assertEqual(self.rodar_correcoes("FIX-1")[0], 0)
        self.assertEqual(self.rodar_correcoes("FIX-2")[0], 2)
        self.assertEqual(self.rodar_correcoes("FIX-3")[0], 2)
        self.assertEqual(self.rodar_correcoes()[0], 2)


class RuidoDoNome(BaseMuda):
    """Medido numa rodada real: cache gerado e nome genérico escondiam os achados que importam."""

    def test_pasta_oculta_e_dado_gerado_nao_sao_chamadores(self):
        self.gravar(".antigas/fase1/tickets.yaml", "Titulo_Antigo")
        self.gravar("grafo/cache.json", "Titulo_Antigo")
        self.assertNotIn("fora de `arquivos`", self.rodar()[1])

    def test_nome_citado_em_arquivos_demais_vira_uma_linha_com_a_contagem(self):
        total = ta.LIMITE_POR_NOME + 1
        for i in range(total):
            self.gravar(f"src/uso/U{i}.cs", "Titulo_Antigo")
        self.gravar("src/uso/Porta.cs", "IPorta p; p.Enviar();")
        codigo, texto = self.rodar()
        self.assertEqual(codigo, 1, texto)
        self.assertIn(f"  `Titulo_Antigo` é citado em {total} arquivos: troque por um nome mais exato", texto)
        self.assertNotIn("src/uso/U0.cs", texto)
        self.assertIn("  src/uso/Porta.cs (IPorta.Enviar)", texto)


if __name__ == "__main__":
    unittest.main()
