"""Pruebas del Lector (con ventanas de Discord simuladas) y del registro de moderación."""
import pathlib
import sys
import tempfile
import threading
import time
import types
import unittest
from unittest import mock

from _util import Banco, cfg_base, ventana, mensaje

from discordvoz import audio
from discordvoz.texto import clave_autor
from discordvoz.lector import lector as modulo_lector
from discordvoz.lector.uia import (autor_desde_etiqueta, destino_desde_etiqueta, es_id_pendiente)
from discordvoz.registro import RegistroSesion

BASE = 1580379848860508434


class Base(unittest.TestCase):
    def setUp(self):
        self.b = None

    def tearDown(self):
        if self.b:
            self.b.cerrar()

    def nuevo(self, **kw):
        self.b = Banco(**kw)
        return self.b


class TestLectura(Base):
    def test_no_lee_el_historial_y_dice_el_nombre_solo_al_cambiar(self):
        b = self.nuevo()
        w = ventana(lista="Mensajes en 💭-charla-general🐰")
        w.lista.add(mensaje(100, "Ana", "viejo"))
        b.paso(w)
        self.assertEqual(b.leidos(), [])
        self.assertEqual(b.vistos, ["Ana"])
        for mid, a, t in [(101, "pablo", "hola chavales"), (102, "pablo", "como estan"), (103, "pablo", "bien?"),
                          (104, "Ana", "bien y tu"), (105, "pablo", "genial")]:
            w.lista.add(mensaje(mid, a, t))
        b.paso(w)
        self.assertEqual(b.leidos(), ["pablo: hola chavales", "como estan", "bien?", "Ana: bien y tu", "pablo: genial"])

    def test_etiquetas(self):
        self.assertEqual(autor_desde_etiqueta("Carla Etiqueta del servidor: XYZ , No? , 19:25"), "Carla")
        self.assertEqual(autor_desde_etiqueta("Ana Etiqueta del servidor: ABC respondiendo a Beto , hi , 19:25"), "Ana")
        self.assertEqual(destino_desde_etiqueta("Ana Etiqueta del servidor: ABC respondiendo a Beto , hi , 19:25"), "Beto")
        self.assertEqual(autor_desde_etiqueta("Dani, el mod del server respondiendo a [CLUB] ✧ Rin ⚝ ✦ , t , 19:25"), "Dani, el mod del server")
        self.assertIsNone(autor_desde_etiqueta("Acciones de los mensajes"))
        self.assertIsNone(destino_desde_etiqueta("Carla , No? , 19:25"))

    def test_respuestas_con_la_voz_correcta(self):
        b = self.nuevo(usuarios={"~Mario": {"voz": "fish:" + "e" * 32, "leer_como": "Mario"},
                                 "Luna ⚡": {"voz": "fish:" + "4" * 32, "leer_como": "Luna"}})
        w = ventana()
        w.lista.add(mensaje(10, "Ana", "viejo"))
        b.paso(w)
        w.lista.add(mensaje(11, "Luna ⚡", "que tal", etiqueta="Luna ⚡ respondiendo a Mario , que tal , 19:30"))
        w.lista.add(mensaje(12, "Luna ⚡", "otra cosa"))
        w.lista.add(mensaje(13, "Dani", "hola", etiqueta="Dani respondiendo a Mario , hola , 19:31"))
        b.paso(w)
        cola = []
        while not b.cola.empty():
            m = b.cola.get()
            cola.append((m.texto, m.perfil["voz"]))
        self.assertEqual(cola[0], ("Luna respondiendo a Mario: que tal", "fish:" + "4" * 32))
        self.assertEqual(cola[1], ("otra cosa", "fish:" + "4" * 32))
        self.assertEqual(cola[2][0], "Dani respondiendo a Mario: hola")
        self.assertNotIn("e" * 32, cola[2][1])  # Dani NO hereda la voz de ~Mario por responderle

    def test_pings_como_nombres(self):
        b = self.nuevo()
        w = ventana()
        w.lista.add(mensaje(10, "Ana", "viejo"))
        b.paso(w)
        w.lista.add(mensaje(11, "Ana", [("ping", "@Mario"), " como estas"]))
        w.lista.add(mensaje(12, "Ana", ["oye ", ("ping", "@everyone"), "vengan"]))
        b.paso(w)
        self.assertEqual(b.leidos(), ["Ana: Mario como estas", "oye todos vengan"])

    def test_cambio_de_canal_no_lee_el_historial(self):
        b = self.nuevo()
        w = ventana(lista="Mensajes en #uno")
        w.lista.add(mensaje(10, "Ana", "uno viejo"))
        b.paso(w)
        w.lista.Name = "Mensajes en #dos"
        w.lista.hijos = [mensaje(50, "Beto", "dos viejo")]
        b.paso(w)
        self.assertEqual(b.leidos(), [])
        w.lista.add(mensaje(51, "Beto", "dos nuevo"))
        b.paso(w)
        self.assertEqual(b.leidos(), ["Beto: dos nuevo"])
        self.assertEqual(b.canales, ["#uno", "#dos"])

    def test_pausa_e_ignorados(self):
        b = self.nuevo()
        b.cfg["ignorar_usuarios"] = [clave_autor("Bot Música")]
        w = ventana()
        w.lista.add(mensaje(10, "Ana", "viejo"))
        b.paso(w)
        w.lista.add(mensaje(11, "Bot Música", "ignorado"))
        b.paso(w)
        w.lista.add(mensaje(12, "Ana", "en pausa"))
        audio.PAUSADO.set()
        b.paso(w)
        audio.PAUSADO.clear()
        w.lista.add(mensaje(13, "Ana", "normal"))
        b.paso(w)
        self.assertEqual(b.leidos(), ["Ana: normal"])


class TestCanales(Base):
    def test_filtro_de_canal(self):
        b = self.nuevo(cfg=cfg_base(canales=["general"]))
        w = ventana(lista="Mensajes en #charla")
        w.lista.add(mensaje(10, "Ana", "viejo"))
        b.paso(w)
        w.lista.add(mensaje(11, "Ana", "no debe leerse"))
        b.paso(w)
        self.assertEqual(b.leidos(), [])
        self.assertIn("no seleccionado", [f.estado for f in b.lector.fuentes.values()][0])
        b.cfg["canales"] = ["charla"]
        b.paso(w)  # al activar el filtro correcto se memoriza lo existente
        w.lista.add(mensaje(12, "Ana", "sí se lee"))
        b.paso(w)
        self.assertEqual(b.leidos(), ["Ana: sí se lee"])

    def test_sin_canal_elegido_no_se_lee_nada(self):
        b = self.nuevo(cfg=cfg_base(exigir_canal=True))
        w = ventana(lista="Mensajes en #privado-con-amigo")
        w.lista.add(mensaje(BASE, "Amigo", "viejo"))
        b.paso(w)
        w.lista.add(mensaje(BASE + 1000, "Amigo", "secreto del privado"))
        b.paso(w)
        self.assertEqual(b.leidos(), [])
        self.assertIn("elige un canal", [f.estado for f in b.lector.fuentes.values()][0])
        b.cfg["canales"] = ["privado"]
        b.paso(w)
        w.lista.add(mensaje(BASE + 2000, "Amigo", "ahora sí"))
        b.paso(w)
        self.assertEqual(b.leidos(), ["Amigo: ahora sí"])

    def test_app_en_un_privado_y_navegador_en_el_canal(self):
        b = self.nuevo(cfg=cfg_base(canales=["charla"]))
        app = ventana("@amigo - Discord", "Mensajes en @amigo", 1)
        nav = ventana("#charla - Discord - Brave", "Mensajes en #charla", 2)
        app.lista.add(mensaje(77, "amigo", "privado viejo"))
        nav.lista.add(mensaje(100, "Ana", "viejo"))
        b.paso(app, nav)
        app.lista.add(mensaje(78, "amigo", "privado nuevo"))
        nav.lista.add(mensaje(101, "Ana", "del canal"))
        b.paso(app, nav)
        self.assertEqual(b.leidos(), ["Ana: del canal"])

    def test_el_mismo_canal_en_dos_ventanas_se_lee_una_vez(self):
        b = self.nuevo()
        a, n = ventana(hwnd=1), ventana("x - Discord - Brave", hwnd=2)
        for w in (a, n):
            w.lista.add(mensaje(100, "Ana", "viejo"))
        b.paso(a, n)
        for w in (a, n):
            w.lista.add(mensaje(101, "Ana", "una sola vez"))
        b.paso(a, n)
        self.assertEqual(b.leidos(), ["Ana: una sola vez"])


class TestCopiasDeMisMensajes(Base):
    def _caso(self, real):
        b = self.nuevo()
        provisional = (BASE >> 22) * (1 << 22) + (1 << 22)
        self.assertTrue(es_id_pendiente(provisional))
        self.assertFalse(es_id_pendiente(BASE))
        w = ventana()
        w.lista.add(mensaje(BASE, "Yo", "viejo"))
        b.paso(w)
        w.lista.add(mensaje(provisional, "Yo", "hola a todos"))
        b.paso(w)
        self.assertEqual(b.leidos(), [])  # mientras está «enviándose» no se lee
        w.lista.quitar(f"chat-messages-1-{provisional}")
        w.lista.add(mensaje(provisional + real, "Yo", "hola a todos"))
        b.paso(w)
        self.assertEqual(b.leidos(), ["Yo: hola a todos"])

    def test_el_id_real_es_mayor_que_el_provisional(self):
        self._caso(12345)

    def test_el_id_real_es_menor_que_el_provisional(self):
        self._caso(-777)

    def test_red_de_seguridad_contra_repetidos(self):
        b = self.nuevo()
        w = ventana()
        w.lista.add(mensaje(BASE, "Yo", "viejo"))
        b.paso(w)
        w.lista.add(mensaje(BASE + 1000, "Yo", "mismo texto"))
        w.lista.add(mensaje(BASE + 2000, "Yo", "mismo texto"))
        b.paso(w)
        self.assertEqual(b.leidos(), ["Yo: mismo texto"])
        b.cfg["ignorar_repetido_segundos"] = 0
        w.lista.add(mensaje(BASE + 3000, "Yo", "otra"))
        w.lista.add(mensaje(BASE + 4000, "Yo", "otra"))
        b.paso(w)
        self.assertEqual(b.leidos(), ["otra", "otra"])


class TestRegistroDeMensajes(Base):
    def test_estados_y_enlaces(self):
        b = self.nuevo(cfg=cfg_base(max_caracteres=40))
        b.cfg["ignorar_usuarios"] = ["molesto"]
        w = ventana()
        w.lista.add(mensaje(10, "Ana", "viejo"))
        b.paso(w)
        w.lista.add(mensaje(11, "Ana", "hola a todos"))
        w.lista.add(mensaje(12, "Molesto", "no me lean"))
        w.lista.add(mensaje(13, "Ana", "un mensaje larguísimo que pasa del máximo de cuarenta caracteres"))
        w.lista.add(mensaje(14, "Ana", [("enlace", "https://ejemplo.com/x")]))
        w.lista.add(mensaje(15, "Beto", ["mira ", ("enlace", "https://e.com/a"), " esto"],
                            etiqueta="Beto respondiendo a Mario , mira esto , 19:30"))
        b.paso(w)
        audio.PAUSADO.set()
        w.lista.add(mensaje(16, "Ana", "en pausa"))
        b.paso(w)
        estados = [(m["autor"], m["estado"]) for m in b.log]
        self.assertEqual(estados, [
            ("Ana", "leído"), ("Molesto", "omitido: usuario ignorado"), ("Ana", "omitido: demasiado largo"),
            ("Ana", "omitido: sin texto que leer"), ("Beto", "leído"), ("Ana", "omitido: en pausa")])
        beto = b.log[4]
        self.assertEqual((beto["destino"], beto["enlaces"], beto["canal"]), ("Mario", ["https://e.com/a"], "#uno"))
        self.assertEqual(b.log[0]["canal_id"], "1")


class TestRegistroEnArchivo(unittest.TestCase):
    def setUp(self):
        self.carpeta = pathlib.Path(tempfile.mkdtemp()) / "logs"

    def info(self, **kw):
        base = dict(hora=time.time(), canal="#general", canal_id="1", mensaje_id="2", autor="Ana", destino="",
                    estado="leído", texto="hola", enlaces=[])
        base.update(kw)
        return base

    def test_formato_y_cabecera(self):
        mediodia = time.mktime((2026, 1, 15, 12, 0, 0, 0, 0, -1))  # reloj fijo: la sesión no cruza la medianoche
        with mock.patch("time.time", return_value=mediodia):
            r = RegistroSesion(self.carpeta)
            r._inicio -= 8300  # 2 h 18 min de sesión
            r.agregar(self.info(autor="Mario", texto="Probando\nprobando"))
            r.agregar(self.info(autor="Dani", destino="Mario", texto="mira esto", enlaces=["ejemplo.com"]))
            r.agregar(self.info(autor="Ana", texto=""))
            self.assertEqual(len(list(self.carpeta.glob("*.parcial.txt"))), 1)  # se va guardando sobre la marcha
            ruta = r.cerrar()
            self.assertEqual(list(self.carpeta.glob("*.parcial.txt")), [])
            texto = ruta.read_text(encoding="utf-8")
            self.assertIn("Desde las ", texto)
            self.assertIn("(2 h 18 min)", texto)
            self.assertIn("Mensajes registrados: 3", texto)
            self.assertIn("[#general] Mario: Probando / probando", texto)
            self.assertIn("Dani (responde a Mario): mira esto [enlaces: ejemplo.com]", texto)
            self.assertIn("Ana: (sin texto: imagen, adjunto u otro)", texto)
            r.agregar(self.info(texto="tarde"))
            self.assertNotIn("tarde", ruta.read_text(encoding="utf-8"))  # tras cerrar no se escribe más

    def test_sesion_interrumpida_se_conserva(self):
        r = RegistroSesion(self.carpeta)
        r.agregar(self.info(autor="Beto"))
        RegistroSesion(self.carpeta)  # la siguiente sesión rescata el parcial
        self.assertEqual([p.name for p in self.carpeta.glob("*.txt")][0].endswith("(sesión interrumpida).txt"), True)

    def test_sin_mensajes_no_crea_archivo(self):
        self.assertIsNone(RegistroSesion(self.carpeta).cerrar())


class TestHiloDelLector(unittest.TestCase):
    def test_correr_se_detiene_al_pedirlo(self):
        import queue
        from discordvoz.voces import Voces
        falso = types.SimpleNamespace(UIAutomationInitializerInThread=lambda: __import__("contextlib").nullcontext(),
                                      GetRootControl=lambda: types.SimpleNamespace(GetChildren=lambda: []))
        sys.modules["uiautomation"] = falso
        cfg = cfg_base(intervalo_lectura=0.01)
        lector = modulo_lector.Lector(cfg, Voces(cfg, ["v1"]), queue.Queue(), on_estado=lambda t: None)
        original = modulo_lector.buscar_ventanas
        modulo_lector.buscar_ventanas = lambda auto, rx: []
        try:
            t = threading.Thread(target=lector.correr)
            t.start()
            time.sleep(0.1)
            lector.detener.set()
            t.join(2)
            self.assertFalse(t.is_alive())
        finally:
            modulo_lector.buscar_ventanas = original


if __name__ == "__main__":
    unittest.main()
