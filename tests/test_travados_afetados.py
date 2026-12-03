"""Testes de skills/molbytes-scaffold/scripts/travados-afetados.py.

    python -m unittest discover tests
"""
import importlib.util
import io
import pathlib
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


if __name__ == "__main__":
    unittest.main()
