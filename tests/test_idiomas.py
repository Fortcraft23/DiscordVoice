"""Pruebas de los idiomas: catálogos completos, huecos correctos, idiomas propios y voces por idioma."""
import ast
import asyncio
import json
import pathlib
import re
import sys
import tempfile
import types
import unittest

from _util import RAIZ, cfg_base

from discordvoz import i18n, tts
from discordvoz.texto import limpiar_texto, nombre_hablado

INCLUIDOS = ("es-419", "es-ES", "en-US", "en-GB")


def textos_del_codigo():
    out = set()
    for ruta in (RAIZ / "discordvoz").rglob("*.py"):
        for n in ast.walk(ast.parse(ruta.read_text(encoding="utf-8"))):
            if (isinstance(n, ast.Call) and getattr(n.func, "id", "") == "tr" and n.args
                    and isinstance(n.args[0], ast.Constant)):
                out.add(n.args[0].value)
    return out


def huecos(t):
    return sorted(re.findall(r"\{(\w+)\}", t))


class Base(unittest.TestCase):
    def setUp(self):
        self.carpeta = i18n.CARPETA_USUARIO
        i18n.CARPETA_USUARIO = pathlib.Path(tempfile.mkdtemp())
        i18n.cargar()

    def tearDown(self):
        i18n.CARPETA_USUARIO = self.carpeta
        i18n.cargar()
        i18n.usar("es-419")


class TestCatalogos(Base):
    def test_estan_los_cuatro(self):
        self.assertTrue(set(INCLUIDOS) <= {c for c, _ in i18n.idiomas()})

    def test_el_ingles_traduce_todo_lo_que_usa_el_codigo(self):
        faltan = textos_del_codigo() - set(i18n.textos_maestros())
        self.assertEqual(faltan, set())

    def test_los_huecos_coinciden(self):
        for ruta in i18n.CARPETA_INCLUIDOS.glob("*.json"):
            for original, traducido in json.loads(ruta.read_text(encoding="utf-8")).items():
                if original != "_meta":
                    self.assertEqual(huecos(original), huecos(traducido), f"{ruta.name}: {original}")

    def test_traducir_y_respaldo(self):
        i18n.usar("en-US")
        self.assertEqual(i18n.tr("▶ Iniciar lectura"), "▶ Start reading")
        i18n.usar("en-GB")
        self.assertEqual(i18n.tr("▶ Iniciar lectura"), "▶ Start reading")  # lo toma de en-US
        i18n.usar("es-ES")
        self.assertEqual(i18n.tr("Siempre encima"), "Siempre visible")
        self.assertEqual(i18n.tr("▶ Iniciar lectura"), "▶ Iniciar lectura")
        self.assertEqual(i18n.usar("xx-XX"), "es-419")

    def test_frases_habladas(self):
        i18n.usar("en-US")
        self.assertEqual(limpiar_texto("@everyone hahahahaha", cfg_base()), "everyone hahaha")
        self.assertEqual(nombre_hablado("___", {}), "someone")


class TestIdiomaPropio(Base):
    def test_plantilla_traduccion_y_errores(self):
        ruta = i18n.guardar_plantilla("fr", "Français")
        datos = json.loads(ruta.read_text(encoding="utf-8"))
        self.assertEqual(datos["_meta"]["respaldo"], "en-US")
        datos["▶ Iniciar lectura"] = "▶ Démarrer"
        datos["Fecha: {fecha}"] = "Date : {fecha.__class__}"   # mal escrita: se ignora
        datos["📂 Logs ({n})"] = "📂 Journaux"                 # falta el hueco: se ignora
        ruta.write_text(json.dumps(datos), encoding="utf-8")
        i18n.cargar()
        i18n.usar("fr")
        self.assertEqual(i18n.tr("▶ Iniciar lectura"), "▶ Démarrer")
        self.assertEqual(i18n.tr("Fecha: {fecha}", fecha="hoy"), "Date: hoy")
        self.assertEqual(i18n.tr("📂 Logs ({n})", n=3), "📂 Logs (3)")
        with self.assertRaises(FileExistsError):
            i18n.guardar_plantilla("fr", "x")
        for malo in ("../x", "francés", "a", "fr/../../x"):
            with self.assertRaises(ValueError):
                i18n.guardar_plantilla(malo, "x")

    def test_archivo_roto_no_rompe_el_programa(self):
        (i18n.CARPETA_USUARIO / "de.json").write_text("{ esto no es json", encoding="utf-8")
        (i18n.CARPETA_USUARIO / "it.json").write_text("[1, 2]", encoding="utf-8")
        i18n.cargar()
        self.assertNotIn("de", [c for c, _ in i18n.idiomas()])


class TestVocesPorIdioma(Base):
    def test_voces_segun_el_idioma(self):
        falsas = [{"ShortName": f"{loc}-{n}", "Locale": loc, "Gender": g} for loc, n, g in (
            ("es-ES", "Elvira", "Female"), ("es-MX", "Jorge", "Male"), ("en-US", "Aria", "Female"),
            ("en-GB", "Ryan", "Male"), ("fr-FR", "Denise", "Female"))]

        async def lista():
            return falsas

        original, sys.modules["edge_tts"] = sys.modules.get("edge_tts"), types.SimpleNamespace(list_voices=lista)
        tts.edge._TODAS.clear()
        try:
            for idioma, primera, total in (("es-ES", "es-ES-Elvira", 2), ("es-419", "es-MX-Jorge", 2),
                                           ("en-GB", "en-GB-Ryan", 2), ("en-US", "en-US-Aria", 2)):
                i18n.usar(idioma)
                pool = tts.edge.armar_pool(cfg_base())
                self.assertEqual((pool[0], len(pool)), (primera, total), idioma)
        finally:
            tts.edge._TODAS.clear()
            if original is None:
                sys.modules.pop("edge_tts")
            else:
                sys.modules["edge_tts"] = original


if __name__ == "__main__":
    unittest.main()
