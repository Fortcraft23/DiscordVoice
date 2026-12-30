"""Pruebas del núcleo: texto, voces, router de motores, Fish, SAPI/Loquendo (con COM simulado) y configuración."""
import asyncio
import http.server
import json
import pathlib
import tempfile
import threading
import time
import types
import unittest

from _util import cfg_base, config

from discordvoz import i18n, tts
from discordvoz.texto import canal_corto, canal_permitido, limpiar_texto, mismo_autor_seguido, nombre_hablado
from discordvoz.tts import fish, sapi
from discordvoz.voces import Voces


class TestTexto(unittest.TestCase):
    def test_limpieza(self):
        cfg = cfg_base(ignorar_enlaces=True)
        self.assertEqual(limpiar_texto("mira esto https://youtube.com/watch?v=abc  jajajajajaja", cfg), "mira esto jajaja")
        self.assertEqual(limpiar_texto("holaaaaa 😂😂 :pepe_laugh: que tal", cfg), "holaa que tal")
        self.assertEqual(limpiar_texto("el precio es 1000 soles a las 10:30:45", cfg), "el precio es 1000 soles a las 10:30:45")
        self.assertEqual(limpiar_texto("**negrita** y ||spoiler||", cfg), "negrita y spoiler")
        self.assertEqual(limpiar_texto("https://tenor.com/view/x", cfg), "")
        self.assertEqual(limpiar_texto("@Mario como estas @everyone", cfg), "Mario como estas todos")

    def test_mensajes_enormes_no_atascan(self):
        cfg = cfg_base()
        t0 = time.time()
        for t in ("a" * 100_000, "palabra-" * 8000, "ja" * 30_000, "😀" * 20_000):
            limpiar_texto(t, cfg)
        self.assertLess(time.time() - t0, 3)

    def test_nombres(self):
        self.assertEqual(nombre_hablado("xX_Dark_Lord_99812_Xx", {}), "xX Dark Lord Xx")
        self.assertEqual(nombre_hablado("Pepe", {"leer_como": "Pepito"}), "Pepito")
        self.assertTrue(mismo_autor_seguido("Pablo ", "pablo", "PABLO"))
        self.assertFalse(mismo_autor_seguido("ana", "pablo", "pablo"))
        self.assertFalse(mismo_autor_seguido("pablo", None, None))

    def test_canales(self):
        self.assertEqual(canal_corto("Mensajes en #general"), "#general")
        cfg = cfg_base(canales=["charla"])
        self.assertTrue(canal_permitido(cfg, "Mensajes en 💭-charla-general🐰"))
        self.assertFalse(canal_permitido(cfg, "Mensajes en #otro"))
        self.assertFalse(canal_permitido(cfg_base(canales=[], exigir_canal=True), "Mensajes en #x"))


class TestVoces(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.orig = config.STATE_PATH
        config.STATE_PATH = self.tmp / "e.json"

    def tearDown(self):
        config.STATE_PATH = self.orig

    def test_asignacion_y_overrides(self):
        cfg = cfg_base()
        cfg["usuarios"] = {"Dani, el mod del server": {"voz": "fish:ABC", "leer_como": "Dani"}, "~mario": {"voz": "es-AR-TomasNeural"}}
        v = Voces(cfg, ["v1", "v2"])
        self.assertEqual(v.para("DANI el mod del server")["voz"], "fish:ABC")
        self.assertEqual(v.para("Marioneta")["voz"], "es-AR-TomasNeural")
        self.assertEqual([v.para(n)["voz"] for n in ("Ana", "Beto", "Ana")], ["v1", "v2", "v1"])
        self.assertEqual(v.para("Ana")["respaldo"]["voz"], "v1")

    def test_limpieza_del_estado_viejo(self):
        config.STATE_PATH.write_text(json.dumps({"asignadas": {
            "carla": {"voz": "v2", "tono": "+0Hz"},
            "ivo respondiendo a jose": {"voz": "v1", "tono": "+0Hz"},
            "mario": {"voz": "a1b2c3d4e5f60718293a4b5c6d7e8f90", "tono": "+0Hz"}}, "siguiente": 9}), encoding="utf-8")
        v = Voces(cfg_base(), ["v1", "v2"])
        self.assertEqual(list(v.estado["asignadas"]), ["carla"])

    def test_el_estado_tiene_tope(self):
        v = Voces(cfg_base(), ["v1", "v2"])
        for i in range(1100):
            v.para(f"nick{i}")
        self.assertLessEqual(len(v.estado["asignadas"]), 1000)


class TestRouter(unittest.TestCase):
    def test_enrutamiento_por_prefijo(self):
        casos = {
            "es-AR-TomasNeural": "edge", "fish:ABC": "fish", "FISH:abc": "fish", "0123456789abcdef0123456789abcdef": "fish",
            "xtts:C:/voces/goku.wav": "xtts", "sapi:Microsoft Sabina": "sapi", "loquendo:Jorge": "sapi", "windows:Helena": "sapi",
        }
        for voz, esperado in casos.items():
            self.assertEqual(tts.enrutar(voz).nombre, esperado, voz)
        self.assertTrue(tts.necesita_respaldo("fish:x"))
        self.assertTrue(tts.necesita_respaldo("loquendo:Jorge"))
        self.assertFalse(tts.necesita_respaldo("es-MX-DaliaNeural"))

    def test_edge_pide_mas_volumen(self):
        pedidos = []

        async def falso(texto, voz, vel, tono, volumen="+0%"):
            pedidos.append(volumen)
            return b"mp3"

        original, tts.edge.edge_sintetizar = tts.edge.edge_sintetizar, falso
        try:
            loop = asyncio.new_event_loop()
            for pct in (50, 100, 150, 200):
                tts.sintetizar(loop, "hola", {"voz": "es-AR-ElenaNeural", "tono": "+0Hz", "velocidad": "+0%"}, cfg_base(volumen=pct))
        finally:
            tts.edge.edge_sintetizar = original
        self.assertEqual(pedidos, ["+0%", "+0%", "+50%", "+100%"])


class TestFish(unittest.TestCase):
    def setUp(self):
        self.vistas = []
        vistas = self.vistas

        class H(http.server.BaseHTTPRequestHandler):
            datos = None

            def _responder(self, cuerpo):
                vistas.append((self.command, self.path, {k.lower(): v for k, v in self.headers.items()}, self.datos))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(cuerpo)

            def do_POST(self):
                self.datos = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                self._responder(b"ID3audio")

            def do_GET(self):
                self._responder(json.dumps({"title": "Goku\nLatino", "_id": "x"}).encode())

            def log_message(self, *a):
                pass

        self.srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.original = fish.url_fish_valida
        fish.url_fish_valida = lambda u: True
        fish.FISH_USO.clear()
        self.cfg = cfg_base(fish_api_key="k123", fish_url=f"http://127.0.0.1:{self.srv.server_port}/v1/tts")

    def tearDown(self):
        fish.url_fish_valida = self.original
        self.srv.shutdown()

    def test_solicitud_y_volumen(self):
        self.cfg["volumen"] = 200
        self.assertEqual(fish.fish_sintetizar("hola", "a" * 32, "+35%", self.cfg), b"ID3audio")
        _, _, cab, cuerpo = self.vistas[-1]
        self.assertEqual(cab["authorization"], "Bearer k123")
        self.assertEqual(cab["model"], "s2.1-pro-free")
        self.assertEqual(cuerpo["reference_id"], "a" * 32)
        self.assertNotIn("prosody", cuerpo)  # el modelo gratuito se envía sin velocidad ni volumen

    def test_modelo_de_pago_envia_velocidad_y_volumen(self):
        self.cfg.update(volumen=200, fish_modelo="s3-pro")
        fish.fish_sintetizar("hola", "a" * 32, "+35%", self.cfg)
        self.assertEqual(self.vistas[-1][3]["prosody"], {"speed": 1.35, "volume": 6.0})

    def test_probar_espera_mas_que_leer(self):
        self.assertEqual(fish.cfg_para_probar({"fish_timeout": 8})["fish_timeout"], 90)
        self.assertEqual(fish.cfg_para_probar({"fish_timeout": 120})["fish_timeout"], 120)
        self.assertLess(config.DEFAULTS["fish_timeout"], config.DEFAULTS["segundos_caducidad"])

    def test_solo_la_url_oficial(self):
        fish.url_fish_valida = self.original
        for u, ok in {"https://api.fish.audio/v1/tts": True, "http://api.fish.audio/v1/tts": False,
                      "https://api.fish.audio.evil.com/v1/tts": False, "https://evil.com/api.fish.audio": False,
                      "https://user@evil.com/": False, "file:///etc/passwd": False}.items():
            self.assertEqual(fish.url_fish_valida(u), ok, u)
        with self.assertRaises(RuntimeError):
            fish.fish_sintetizar("hola", "a" * 32, "+0%", dict(self.cfg, fish_url="https://evil.example.com/v1/tts"))
        self.assertEqual(self.vistas, [])  # la clave no salió a ningún sitio

    def test_tope_por_minuto(self):
        self.cfg["fish_max_caracteres_minuto"] = 100
        ok = bloqueados = 0
        for _ in range(8):
            try:
                fish.fish_sintetizar("x" * 30, "a" * 32, "+0%", self.cfg)
                ok += 1
            except RuntimeError:
                bloqueados += 1
        self.assertEqual((ok, bloqueados), (3, 5))

    def test_sin_clave(self):
        with self.assertRaises(RuntimeError):
            fish.fish_sintetizar("hola", "a" * 32, "+0%", dict(self.cfg, fish_api_key=""))

    def test_id_suelto_se_normaliza(self):
        self.assertEqual(fish.normalizar("a1b2c3d4e5f60718293a4b5c6d7e8f90"), "fish:a1b2c3d4e5f60718293a4b5c6d7e8f90")
        self.assertTrue(fish.es_fish("fish:x") and fish.es_fish("a" * 32) and not fish.es_fish("es-AR-TomasNeural"))

    def test_nombre_de_la_voz(self):
        self.assertEqual(fish.titulo_modelo("fish:" + "a" * 32, self.cfg), "Goku Latino")
        metodo, ruta, cab, _ = self.vistas[-1]
        self.assertEqual((metodo, ruta, cab["authorization"]), ("GET", "/model/" + "a" * 32, "Bearer k123"))
        with self.assertRaises(ValueError):
            fish.titulo_modelo("corto", self.cfg)
        with self.assertRaises(RuntimeError):
            fish.titulo_modelo("a" * 32, dict(self.cfg, fish_api_key=""))


class FalsoToken:
    def __init__(self, desc, vendor):
        self.desc, self.vendor = desc, vendor

    def GetDescription(self):
        return self.desc

    def GetAttribute(self, nombre):
        return self.vendor if nombre == "Vendor" else ""


class TestSapi(unittest.TestCase):
    """Windows no existe aquí: se simula SAPI para probar la lógica (búsqueda, ritmo, diagnóstico, síntesis)."""

    VOCES = [("Microsoft Sabina Desktop", "Microsoft"), ("Loquendo Jorge", "Loquendo S.p.A."), ("Diego", "Loquendo")]

    def test_busqueda_de_voces(self):
        self.assertEqual(sapi.buscar_indice("sabina", self.VOCES), 0)
        self.assertEqual(sapi.buscar_indice("loquendo jorge", self.VOCES), 1)
        self.assertEqual(sapi.buscar_indice("loquendo diego", self.VOCES), 2)  # «Diego» solo tiene el fabricante Loquendo
        self.assertIsNone(sapi.buscar_indice("loquendo leonor", self.VOCES))

    def test_ritmo(self):
        self.assertEqual(sapi.ritmo("+0%"), 0)
        self.assertEqual(sapi.ritmo("+35%"), 3)
        self.assertEqual(sapi.ritmo("-30%"), -3)
        self.assertEqual(sapi.ritmo("+500%"), 6)  # la velocidad se limita a 2x en todos los motores

    def test_diagnostico_con_y_sin_loquendo(self):
        import sys
        original = (sapi.sys, sapi.listar)
        try:
            sapi.sys = types.SimpleNamespace(platform="linux")
            self.assertIn("solo existen en Windows", sapi.diagnostico()["texto"])
            sapi.sys = types.SimpleNamespace(platform="win32")
            sys.modules.setdefault("comtypes", types.SimpleNamespace())
            sapi.listar = lambda refrescar=False: self.VOCES
            self.assertTrue(sapi.diagnostico()["loquendo"])
            sapi.listar = lambda refrescar=False: self.VOCES[:1]
            d = sapi.diagnostico()
            self.assertFalse(d["loquendo"])
            self.assertIn("32 bits", d["texto"])
        finally:
            sapi.sys, sapi.listar = original

    def _sintetizar_falso(self, voz):
        escritos = {}

        class Flujo:
            Format = types.SimpleNamespace(Type=None)

            def Open(self, ruta, modo):
                escritos["ruta"], escritos["modo"] = ruta, modo

            def Close(self):
                pass

        class Motor:
            Voice = None
            Rate = 0

            def GetVoices(self):
                return types.SimpleNamespace(Count=3, Item=lambda i: FalsoToken(*TestSapi.VOCES[i]))

            def Speak(self, texto, flags):
                escritos.update(texto=texto, voz=self.Voice.desc, ritmo=self.Rate)
                pathlib.Path(escritos["ruta"]).write_bytes(b"RIFF" + b"\x00" * 200)

        motor = Motor()
        com = types.SimpleNamespace(CreateObject=lambda prog: Flujo())
        original = (sapi._com, sapi._motor)
        sapi._com, sapi._motor = (lambda: com), (lambda: motor)
        try:
            return tts.enrutar(voz).sintetizar("hola", voz, {"velocidad": "+35%"}, cfg_base(), None), escritos
        finally:
            sapi._com, sapi._motor = original

    def test_sintesis_con_com_falso(self):
        datos, escritos = self._sintetizar_falso("loquendo:Jorge")
        self.assertTrue(datos.startswith(b"RIFF"))
        self.assertEqual((escritos["texto"], escritos["voz"], escritos["ritmo"], escritos["modo"]),
                         ("hola", "Loquendo Jorge", 3, 3))
        with self.assertRaises(RuntimeError) as e:
            self._sintetizar_falso("loquendo:Leonor")
        self.assertIn("no encuentro la voz", str(e.exception))


class TestConfig(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.orig = config.CONFIG_PATH
        config.CONFIG_PATH = self.tmp / "c.json"

    def tearDown(self):
        config.CONFIG_PATH = self.orig
        i18n.usar("es-419")  # cargar_config cambia el idioma activo

    def test_idioma_segun_el_caso(self):
        original = i18n.detectar_idioma
        i18n.detectar_idioma = lambda: "en-GB"
        try:
            self.assertEqual(config.cargar_config()["idioma"], "en-GB")  # instalación nueva: el del sistema
        finally:
            i18n.detectar_idioma = original
        config.CONFIG_PATH.write_text(json.dumps({"usuarios": {}}), encoding="utf-8")
        config.cargar_config()
        self.assertEqual(i18n.actual(), "es-419")  # configuración anterior: sigue en español

    def test_instalacion_nueva_es_segura(self):
        c = config.cargar_config()
        self.assertTrue(c["exigir_canal"])
        self.assertFalse(c["registro_activo"])
        self.assertEqual(c["fish_api_key"], "")
        self.assertTrue(config.CONFIG_PATH.exists())

    def test_configuracion_antigua_conserva_el_registro(self):
        config.CONFIG_PATH.write_text(json.dumps({"canales": ["x"], "usuarios": {}}), encoding="utf-8")
        self.assertTrue(config.cargar_config()["registro_activo"])


if __name__ == "__main__":
    unittest.main()
