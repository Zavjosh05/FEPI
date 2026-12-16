"""Regresiones del selector. Solo biblioteca estándar y repositorios temporales para probar Git."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from impacto import mapa
from impacto.cambios import cambios, huella, ruta_explicita, solo_casos
from impacto.ejecucion import agrupar, docker, tandas
from impacto.seleccion import Indice, Plan, seleccionar
from pruebas_afectadas import ejecutar, RAIZ


class Reglas(unittest.TestCase):
    def test_detener_la_demo_no_detiene_las_pruebas(self):
        for maquina in ("1", "2", "3"):
            cmd = docker(maquina)
            self.assertEqual(cmd[cmd.index("-p") + 1], f"fepi_impacto_{maquina}")
            self.assertIn(f"BD_NOMBRE=probosque_impacto_{maquina}", cmd)

    @classmethod
    def setUpClass(cls):
        cls.indice = Indice.leer(RAIZ)

    def test_patrones_con_destino(self):
        self.assertFalse(self.indice.errores)
        for p, tabla in (("sistema", mapa.RUTAS), ("sistema", mapa.APPS), ("calculadora", mapa.CALCULADORA)):
            plan = Plan(self.indice)
            plan.agregar(p, " ".join(tabla.values()), "control")
            self.assertEqual(plan.completas, {})

    def test_avance_peg_por_folio_desde_lanzador_y_comando(self):
        for archivo in ("scripts_prueba/peg_ministraciones.bat", "scripts_prueba/peg_ministraciones.sh",
                        "scripts_prueba/PEG/por_folio.bat", "nucleo/peg_ministraciones.py",
                        "nucleo/management/commands/peg_ministraciones.py"):
            plan = seleccionar(self.indice, ["sistema/" + archivo])
            self.assertFalse(plan.completas, archivo)
            self.assertIn("sistema/pruebas/test_nucleo_peg_ministraciones.py", plan.archivos)
            if archivo.endswith(".py"):
                self.assertIn("sistema/pruebas/test_firmas_autografas_pdf.py", plan.archivos)
                self.assertIn("sistema/pruebas/test_expediente_digital_completo.py", plan.archivos)

    def test_aisla_una_prueba_del_navegador(self):
        ruta = "sistema/pruebas/e2e/test_recorrido_captura_local.py"
        self.assertEqual(set(seleccionar(self.indice, [ruta]).archivos), {ruta})

    def test_duplicados_distingue_caso_de_ayudante_compartido(self):
        ruta = "sistema/pruebas/test_hu_1_1_duplicados.py"
        self.assertEqual(set(seleccionar(self.indice, [ruta], solo_casos={ruta}).archivos), {ruta})
        plan = seleccionar(self.indice, [ruta])
        self.assertIn("sistema/pruebas/test_hu_1_1_continuidad.py", plan.archivos)
        self.assertIn("sistema/pruebas/e2e/test_recorrido_hu_1_1_continuidad.py", plan.archivos)

    def test_una_guia_puede_ser_consumidora_de_otra(self):
        plan = seleccionar(self.indice, ["sistema/pruebas/e2e/test_guia_cc.py"])
        for programa in ("ps", "rhf", "psa", "peg", "peg_anual"):
            self.assertIn(f"sistema/pruebas/e2e/test_guia_{programa}.py", plan.archivos)

    def test_duplicados_alcanza_registro_y_continuidad_sin_arrastrar_cheques(self):
        plan = seleccionar(self.indice, ["sistema/recepcion/duplicados.py"])
        for nombre in ("test_hu_1_1_duplicados", "test_hu_1_1_continuidad", "e2e/test_guia_peg_anual"):
            self.assertIn(f"sistema/pruebas/{nombre}.py", plan.archivos)
        self.assertNotIn("sistema/pruebas/test_hu_5_3.py", plan.archivos)

    def test_eliminar_un_servicio_cubre_el_producto(self):
        ruta = "sistema/pagos/cheques.py"
        self.assertIn("sistema", seleccionar(self.indice, [ruta], eliminados={ruta}).completas)

    def test_cheques_incluye_saldos_plazos_y_recorridos(self):
        plan = seleccionar(self.indice, ["sistema/pagos/cheques.py"])
        for modulo in ("test_hu_5_3", "test_hu_5_1_saldos", "test_nucleo_plazos_bordes",
                       "e2e/test_recorrido_hu_5_3", "e2e/test_guia_psa"):
            self.assertIn(f"sistema/pruebas/{modulo}.py", plan.archivos)
        self.assertNotIn("sistema/pruebas/test_hu_1_1_duplicados.py", plan.archivos)
        self.assertFalse(plan.completas)

    def test_mfs_incluye_ambos_lados_de_la_verificacion(self):
        plan = seleccionar(self.indice, ["sistema/ejecucion/templates/ejecucion/verificacion/_pestana.html"])
        for nombre in ("test_hu_4_2", "test_nucleo_validacion_archivos", "e2e/test_guia_mfs"):
            self.assertIn(f"sistema/pruebas/{nombre}.py", plan.archivos)

    def test_mezcla_documentos_y_dos_productos(self):
        rutas = ["AGENTS.md", "documentacion/5_seguimiento/AVANCE.md", "sistema/estaticos/js/ficha_filtro.js",
                 "calculadora/src/especies_infys.py"]
        plan = seleccionar(self.indice, rutas)
        self.assertIn("sistema/pruebas/e2e/test_recorrido_hu_8_1_filtro.py", plan.archivos)
        self.assertIn("calculadora/pruebas/test_hu_7_5_especies_por_municipio.py", plan.archivos)
        self.assertNotIn("sistema/pruebas/test_hu_8_10.py", plan.archivos)
        self.assertEqual(len(plan.notas), 2)
        self.assertFalse(plan.completas)

    def test_modelos_reglas_y_rutas_desconocidas_amplian(self):
        for ruta in ("sistema/nucleo/models.py", "sistema/recepcion/migrations/0012.py", "sistema/reglas/PEG.json",
                     "sistema/pruebas/conftest.py", "sistema/pruebas/test_desaparecio.py", "sistema/nuevo/comun.py"):
            with self.subTest(ruta=ruta):
                self.assertEqual(set(seleccionar(self.indice, [ruta]).completas), {"sistema"})
        self.assertEqual(len(seleccionar(self.indice, ["fuera/otro.py"]).completas), 2)
        self.assertTrue(seleccionar(self.indice, ["herramientas/impacto/mapa.py"]).herramienta)

    def test_casos_desde_el_registro_y_su_guia_no_amplian(self):
        plan = seleccionar(self.indice, ["sistema/nucleo/casos_inicio/ps.py", "herramientas/casos_guia.py"])
        self.assertFalse(plan.completas)
        self.assertIn("sistema/pruebas/test_nucleo_escenario_inicio.py", plan.archivos)
        self.assertIn("sistema/pruebas/test_nucleo_documentos_prueba.py", plan.archivos)

    def test_raster_alcanza_ambas_aplicaciones(self):
        plan = seleccionar(self.indice, ["calculadora/resultados/serie/cobertura.tif"])
        self.assertIn("calculadora", plan.completas)
        self.assertIn("sistema/pruebas/test_hu_4_2.py", plan.archivos)

    def test_documentacion_sola_no_lanza_pytest(self):
        plan = seleccionar(self.indice, ["AGENTS.md", "documentacion/5_seguimiento/AVANCE.md"])
        self.assertEqual(tandas(RAIZ, plan, "2", "tmp"), [])

    def test_marcadores_en_un_solo_archivo_y_sin_duplicados(self):
        casos = [("a.py::uno[CC]", False), ("a.py::uno[PEG]", False), ("a.py::concurrencia", True)]
        grupos = agrupar("sistema", casos)
        self.assertEqual(len(grupos["Rápidas"]), 2)
        self.assertEqual(grupos["Navegador"], ["a.py::concurrencia"])
        with self.assertRaises(RuntimeError):
            agrupar("sistema", casos * 2)

    @patch("impacto.ejecucion.recopilar")
    def test_completa_usa_las_rutas_de_cada_entorno(self, recopilar):
        indice = Indice()
        indice.pruebas["sistema"]["sistema/pruebas/test_a.py"] = set()
        indice.pruebas["calculadora"]["calculadora/pruebas/test_b.py"] = set()
        plan = seleccionar(indice, [], completa=True)
        recopilar.side_effect = [([("pruebas/test_a.py::test_1", False)], "sistema"),
                                 ([("calculadora/pruebas/test_b.py::test_2", False)], "calculadora")]
        resultado = tandas(RAIZ, plan, "1", "tmp")
        self.assertEqual([c.args[1][-1] for c in recopilar.call_args_list], ["pruebas", "calculadora/pruebas"])
        self.assertEqual([t.nombre for t in resultado], ["Selector", "Migraciones", "Rápidas", "Calculadora"])

    @patch("impacto.ejecucion.recopilar")
    def test_una_seleccion_vacia_nunca_se_aprueba(self, recopilar):
        ruta = "sistema/pruebas/e2e/test_recorrido_captura_local.py"
        recopilar.return_value = ([], "")
        with self.assertRaises(RuntimeError):
            tandas(RAIZ, seleccionar(self.indice, [ruta]), "3", "tmp")
        self.assertEqual(recopilar.call_count, 2)

    @patch("impacto.ejecucion.recopilar")
    def test_no_inicia_una_tanda_sin_casos(self, recopilar):
        ruta = "sistema/pruebas/e2e/test_recorrido_captura_local.py"
        recopilar.return_value = ([("pruebas/e2e/test_recorrido_captura_local.py::test_uno", True)], "v")
        resultado = tandas(RAIZ, seleccionar(self.indice, [ruta]), "2", "tmp")
        self.assertEqual([t.nombre for t in resultado], ["Navegador"])
        self.assertIn("BD_NOMBRE=probosque_impacto_2", resultado[0].comando)
        self.assertNotEqual(docker("1"), docker("3"))


class Repositorio(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.raiz = Path(temp.name)
        self.git("init", "-q")
        self.ruta = "sistema/pruebas/test_ejemplo.py"
        self.inicial = "def ayuda(): return 1\ndef test_uno(): assert ayuda() == 1\n"
        self.escribir(self.ruta, self.inicial)
        self.escribir("antiguo á.txt", "uno")
        self.git("add", "--", self.ruta, "antiguo á.txt")
        self.git("commit", "-qm", "Base de prueba")

    def escribir(self, nombre, contenido):
        archivo = self.raiz / nombre
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_text(contenido, encoding="utf-8")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Pruebas", "-c", "user.email=pruebas@example.invalid",
                        "-c", "commit.gpgsign=false", *args], cwd=self.raiz, check=True, capture_output=True)

    def test_cubre_commits_indice_copia_y_archivos_nuevos(self):
        self.assertFalse(cambios(self.raiz).rutas)
        self.git("mv", "antiguo á.txt", "actual á.txt")
        self.git("commit", "-qm", "Renombre")
        self.escribir("extra.py", "x=3")
        self.git("add", "--", "extra.py")
        self.escribir(self.ruta, self.inicial + "# cambio")
        self.escribir("nuevo archivo.py", "x=2")
        self.escribir("acceso.lnk", "local")
        self.assertEqual(cambios(self.raiz, "HEAD~1").rutas,
                         {"antiguo á.txt", "actual á.txt", "extra.py", self.ruta, "nuevo archivo.py"})

    def test_eliminar_un_archivo_y_distinguir_un_cambio_interno(self):
        (self.raiz / "antiguo á.txt").unlink()
        self.assertIn("antiguo á.txt", cambios(self.raiz).rutas)
        self.escribir(self.ruta, self.inicial.replace("== 1", "== 2"))
        self.assertTrue(solo_casos(self.raiz, "HEAD", self.ruta))
        self.escribir(self.ruta, self.inicial.replace("return 1", "return 2"))
        self.assertFalse(solo_casos(self.raiz, "HEAD", self.ruta))
        with self.assertRaises(ValueError):
            ruta_explicita(self.raiz, "../archivo.py")

    def test_ciclo_de_importaciones_termina(self):
        self.escribir("sistema/pruebas/a.py", "from . import b")
        self.escribir("sistema/pruebas/b.py", "from . import a")
        self.escribir(self.ruta, "from . import a")
        plan = seleccionar(Indice.leer(self.raiz), ["sistema/pruebas/b.py"])
        self.assertEqual(set(plan.archivos), {self.ruta})

    def test_huella_cambia_aunque_la_ruta_siga_siendo_la_misma(self):
        self.escribir(self.ruta, "x=1")
        firma = huella(self.raiz, cambios(self.raiz), ())
        self.escribir(self.ruta, "x=2")
        self.assertNotEqual(firma, huella(self.raiz, cambios(self.raiz), ()))

    def test_interrupcion_repite_solo_lo_incompleto(self):
        ruta = self.raiz / "estado.json"
        lotes = [Mock(nombre="Rápidas"), Mock(nombre="Navegador")]
        lotes[1].ejecutar.side_effect = [KeyboardInterrupt(), None, None]

        def correr(firma):
            ejecutar(lotes, ruta, {"huella": firma, "aprobadas": {}}, True, lambda: None)

        with self.assertRaises(KeyboardInterrupt):
            correr("a")
        self.assertEqual(json.loads(ruta.read_text(encoding="utf-8"))["en_curso"], "Navegador")
        correr("a")
        self.assertEqual([t.ejecutar.call_count for t in lotes], [1, 2])
        correr("b")
        self.assertEqual([t.ejecutar.call_count for t in lotes], [2, 3])
