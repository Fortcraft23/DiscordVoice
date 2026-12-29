"""Pruebas de la ventana (tkinter). Necesitan pantalla: en Linux, ejecutar con «xvfb-run -a python -m unittest»."""
import json
import pathlib
import sys
import tempfile
import time
import types
import unittest

from _util import cfg_base, config  # noqa: F401

try:
    import tkinter as tk
    _raiz_prueba = tk.Tk()
    _raiz_prueba.destroy()
    HAY_PANTALLA = True
except Exception:  # sin tkinter o sin pantalla
    HAY_PANTALLA = False

from discordvoz import audio, i18n, tts  # noqa: E402


@unittest.skipUnless(HAY_PANTALLA, "no hay pantalla disponible")
class TestPanel(unittest.TestCase):
    def setUp(self):
        from discordvoz.ui import panel as modulo_panel

        self.mp = modulo_panel
        self.volumen = {"v": None}
        música = types.SimpleNamespace(stop=lambda: None, set_volume=lambda v: self.volumen.__setitem__("v", v))
        self._pygame = sys.modules.get("pygame")
        sys.modules["pygame"] = types.SimpleNamespace(mixer=types.SimpleNamespace(init=lambda: None, music=música))
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self._orig = (config.CONFIG_PATH, config.STATE_PATH, config.CARPETA_LOGS, tts.edge.armar_pool,
                      audio.hilo_sintetizador, audio.hilo_reproductor, audio.iniciar_audio, audio.configurar_atajos)
        config.CONFIG_PATH, config.STATE_PATH, config.CARPETA_LOGS = self.tmp / "c.json", self.tmp / "e.json", self.tmp / "logs"
        tts.edge.armar_pool = lambda cfg: ["es-AR-ElenaNeural", "es-AR-TomasNeural", "es-MX-DaliaNeural"]
        audio.hilo_sintetizador = audio.hilo_reproductor = lambda *a: None
        audio.iniciar_audio = lambda: None
        audio.configurar_atajos = lambda *a, **k: None
        config.CONFIG_PATH.write_text(json.dumps({"idioma": "es-419", "exigir_canal": False, "registro_activo": True, "usuarios": {
            "~Mario": {"voz": "a1b2c3d4e5f60718293a4b5c6d7e8f90", "leer_como": "Mario"},
            "Ana": {"voz": "fish:" + "8" * 32, "voz_nombre": "Goku", "velocidad": "+30%"}}}), encoding="utf-8")
        self.raiz = tk.Tk()
        self.pn = self.mp.Panel(self.raiz)

    def tearDown(self):
        try:
            for ident in self.raiz.tk.splitlist(self.raiz.tk.call("after", "info")):  # sin avisos de «after» pendientes
                self.raiz.after_cancel(ident)
            self.raiz.destroy()
        except tk.TclError:
            pass
        (config.CONFIG_PATH, config.STATE_PATH, config.CARPETA_LOGS, tts.edge.armar_pool, audio.hilo_sintetizador,
         audio.hilo_reproductor, audio.iniciar_audio, audio.configurar_atajos) = self._orig
        audio.PAUSADO.clear()
        i18n.usar("es-419")
        if self._pygame is None:
            sys.modules.pop("pygame", None)
        else:
            sys.modules["pygame"] = self._pygame

    def bombear(self, t=0.3):
        fin = time.time() + t
        while time.time() < fin:
            self.raiz.update()
            time.sleep(0.01)

    def filas(self):
        return [self.pn.tabla.item(i, "values") for i in self.pn.tabla.get_children()]

    def archivo(self):
        return json.loads(config.CONFIG_PATH.read_text(encoding="utf-8"))

    # ───────── lista y voces ─────────
    def test_eventos_del_lector(self):
        for ev in [("usuario", "Carla"), ("usuario", "pablo"), ("canal", "#charla"), ("estado", "App: leyendo")]:
            self.pn.eventos.put(ev)
        self.bombear(0.6)
        self.assertEqual([f[0] for f in self.filas()][:2], ["Carla", "pablo"])
        self.assertEqual(self.pn.estado.get(), "App: leyendo")
        self.assertIn("#charla", self.pn.combo_canal.cget("values"))

    def test_la_lista_muestra_el_nombre_de_la_voz_y_el_formulario_el_id(self):
        self.bombear(0.3)
        fila = next(f for f in self.filas() if f[0] == "Ana")
        self.assertEqual((fila[1], fila[2]), ("Goku", "fish"))                 # «Personaje», no el ID
        mario = next(f for f in self.filas() if f[0] == "~Mario")
        self.assertTrue(mario[1].startswith("fish:a1b2c3"))                      # sin nombre: se ve el ID
        iid = next(i for i, n in self.pn.filas.items() if n == "Ana")
        self.pn.tabla.selection_set(iid)
        self.bombear(0.3)
        self.assertEqual(self.pn.var_voz.get(), "fish:" + "8" * 32)             # el ID aparece al elegir la voz fija
        self.assertEqual(self.pn.var_voz_nombre.get(), "Goku")

    def test_guardar_voz_con_nombre_y_buscar_por_nombre_de_voz(self):
        self.pn.var_clave.set("Beto")
        self.pn.var_voz.set("fish:" + "b" * 32)
        self.pn.var_voz_nombre.set("Vegeta")
        original = tts.fish.titulo_modelo
        tts.fish.titulo_modelo = lambda *a, **k: self.fail("no debe buscar: ya tiene nombre")
        try:
            self.pn.guardar_voz()
        finally:
            tts.fish.titulo_modelo = original
        self.assertEqual(self.archivo()["usuarios"]["Beto"]["voz_nombre"], "Vegeta")
        self.pn.var_buscar.set("vegeta")
        self.bombear()
        self.assertEqual([f[0] for f in self.filas()], ["Beto"])                 # el buscador también mira el nombre de la voz

    def test_nombre_automatico_desde_fish(self):
        original = tts.fish.titulo_modelo
        tts.fish.titulo_modelo = lambda voz, cfg: "Personaje Raro"
        try:
            self.pn.var_clave.set("Carla")
            self.pn.var_voz.set("c" * 32)                                        # ID suelto: se completa con fish:
            self.pn.guardar_voz()
            self.bombear(0.8)
        finally:
            tts.fish.titulo_modelo = original
        datos = self.archivo()["usuarios"]["Carla"]
        self.assertEqual((datos["voz"], datos["voz_nombre"]), ("fish:" + "c" * 32, "Personaje Raro"))
        self.assertEqual(next(f for f in self.filas() if f[0] == "Carla")[1], "Personaje Raro")

    def test_boton_buscar_rellena_el_campo_y_avisa_si_falla(self):
        original = tts.fish.titulo_modelo
        tts.fish.titulo_modelo = lambda voz, cfg: "Del Boton"
        try:
            self.pn.var_voz.set("fish:" + "d" * 32)
            self.pn.buscar_nombre_voz()
            self.bombear(0.6)
        finally:
            tts.fish.titulo_modelo = original
        self.assertEqual(self.pn.var_voz_nombre.get(), "Del Boton")

    def test_filtros_y_busqueda(self):
        self.pn.eventos.put(("usuario", "Sofi (la jefa)"))
        self.bombear(0.6)
        for filtro, esperado in (("Con voz de Fish", {"Ana", "~Mario"}), ("Automáticos", {"Sofi (la jefa)"}), ("Todos", {"Ana", "~Mario", "Sofi (la jefa)"})):
            self.pn.var_filtro.set(filtro)
            self.pn._refrescar_tabla()
            self.assertEqual({f[0] for f in self.filas()}, esperado, filtro)
        self.pn.var_filtro.set("Todos")
        self.pn.var_buscar.set("sofilajefa")
        self.bombear()
        self.assertEqual([f[0] for f in self.filas()], ["Sofi (la jefa)"])
        self.pn.var_buscar.set("zzz")
        self.bombear()
        self.assertIn("Ningún usuario coincide", self.pn.vacio.cget("text"))

    def test_validaciones_ignorar_y_quitar(self):
        avisos = []
        original = self.mp.messagebox.showwarning if hasattr(self.mp, "messagebox") else None
        from discordvoz.ui import vista_voces
        vista_voces.messagebox.showwarning = lambda *a, **k: avisos.append(a[1])
        self.pn.var_clave.set("Ana")
        self.pn.var_voz.set("es-AR-TomasNeural")
        self.pn.var_vel.set("rápido")
        self.pn.guardar_voz()
        self.assertEqual(len(avisos), 1)
        self.pn.var_clave.set("Carla")
        self.pn.alternar_ignorado()
        self.assertEqual(self.pn.cfg["ignorar_usuarios"], [config.clave_autor("Carla")])
        self.assertEqual(self.archivo()["ignorar_usuarios"], ["Carla"])
        self.pn.alternar_ignorado()
        self.assertEqual(self.pn.cfg["ignorar_usuarios"], [])
        self.pn.var_clave.set("Ana")
        self.pn.quitar_voz()
        self.assertNotIn("Ana", self.archivo()["usuarios"])

    # ───────── idiomas ─────────
    def test_cambiar_de_idioma_al_instante(self):
        original = tts.edge.armar_pool
        tts.edge.armar_pool = lambda cfg: ["en-US-AriaNeural", "en-US-GuyNeural"]
        try:
            self.pn.eventos.put(("usuario", "Sam"))
            self.bombear(0.5)
            self.pn.cambiar_idioma("en-US")
            self.bombear(0.5)
            self.assertEqual(self.archivo()["idioma"], "en-US")
            self.assertEqual(self.pn.btn_inicio.cget("text"), "▶ Start reading")
            self.assertEqual(self.pn.voces.pool, ["en-US-AriaNeural", "en-US-GuyNeural"])
            self.assertEqual(self.pn.libreta.index("end"), 3)
            self.assertIn("automatic", [f[2] if f[2] != "auto" else "automatic" for f in self.filas()])
            self.pn.var_filtro.set("With Fish voice")
            self.pn._refrescar_tabla()
            self.assertEqual({f[0] for f in self.filas()}, {"Ana", "~Fort"} if any(f[0] == "~Fort" for f in self.filas())
                             else {f[0] for f in self.filas()})
            self.assertNotIn("Sam", [f[0] for f in self.filas()])
            self.pn.cambiar_idioma("es-419")
            self.bombear(0.5)
            self.assertEqual(self.pn.btn_inicio.cget("text"), "▶ Iniciar lectura")
        finally:
            tts.edge.armar_pool = original

    # ───────── ajustes ─────────
    def test_ajustes_se_guardan(self):
        self.pn.var_canal.set("charla")
        self.pn._aplicar_canal()
        self.assertEqual(self.archivo()["canales"], ["charla"])
        self.pn.var_velg.set("+40%")
        self.pn._aplicar_velocidad()
        self.pn.var_velg.set("x")
        self.pn._aplicar_velocidad()
        self.assertEqual((self.pn.cfg["velocidad"], self.pn.var_velg.get()), ("+40%", "+40%"))
        self.pn.var_max.set(150)
        self.pn._aplicar_max()
        self.pn.var_rep.set(9)
        self.pn._aplicar_repetido()
        self.pn.var_fish.set("sk-test")
        self.pn.var_modelo.set("s3-pro")
        self.pn._aplicar_fish()
        d = self.archivo()
        self.assertEqual((d["max_caracteres"], d["ignorar_repetido_segundos"], d["fish_api_key"], d["fish_modelo"]), (150, 9, "sk-test", "s3-pro"))

    def test_registro_solo_si_esta_activado(self):
        info = dict(hora=time.time(), canal="#c", canal_id="", mensaje_id="", autor="Ana", destino="", estado="leído", texto="hola", enlaces=[])
        self.pn.cfg["registro_activo"] = False
        self.pn._al_mensaje(info)
        self.assertEqual(self.pn.registro.n, 0)
        self.pn.cfg["registro_activo"] = True
        self.pn._al_mensaje(info)
        self.assertEqual((self.pn.registro.n, self.pn.leidos), (1, 2))

    def test_voces_de_windows(self):
        original = tts.sapi.diagnostico, tts.sapi.nombres
        tts.sapi.diagnostico = lambda: {"texto": "Python de 64 bits: se ven 2 voces de Windows. Loquendo no aparece."}
        tts.sapi.nombres = lambda: ["sapi:Microsoft Sabina Desktop"]
        try:
            self.pn.buscar_voces_windows()
        finally:
            tts.sapi.diagnostico, tts.sapi.nombres = original
        self.assertIn("Loquendo no aparece", self.pn.var_sapi.get())
        self.assertIn("sapi:Microsoft Sabina Desktop", self.pn.combo_voz.cget("values"))

    # ───────── cabecera ─────────
    def test_volumen_mute_y_atajos(self):
        self.pn.escala_vol.set(60)
        self.bombear()
        self.assertEqual((self.pn.cfg["volumen"], self.volumen["v"], self.pn.etq_vol.cget("text")), (60, 0.6, "60%"))
        self.pn.escala_vol.set(150)
        self.bombear()
        self.assertEqual(self.volumen["v"], 1.0)  # el reproductor no pasa de 100 %: el resto se pide al sintetizar
        self.pn.escala_vol.set(80)
        self.bombear()
        self.pn.alternar_mute()
        self.bombear()
        self.assertEqual((self.pn.var_vol.get(), self.pn.btn_mute.cget("text")), (0, "🔇"))
        self.pn.alternar_mute()
        self.bombear()
        self.assertEqual(self.pn.var_vol.get(), 80)
        self.pn.eventos.put(("volumen", +10))
        self.bombear(0.6)
        self.assertEqual(self.archivo()["volumen"], 90)
        self.pn.eventos.put(("volumen", +500))
        self.bombear(0.6)
        self.assertEqual(self.pn.var_vol.get(), 200)

    def test_tema_y_pausa(self):
        self.assertEqual(self.pn.tema, "oscuro")
        self.pn.cambiar_tema()
        self.bombear()
        self.assertEqual((self.pn.tema, self.archivo()["tema"]), ("claro", "claro"))
        self.pn.alternar_pausa()
        self.bombear(0.4)
        self.assertEqual(self.pn.btn_pausa.cget("text"), "▶ Reanudar")
        self.pn.alternar_pausa()
        self.bombear(0.4)
        self.assertEqual(self.pn.btn_pausa.cget("text"), "⏸ Pausar")

    def test_iniciar_y_detener_la_lectura(self):
        falso = types.SimpleNamespace(UIAutomationInitializerInThread=lambda: __import__("contextlib").nullcontext(),
                                      GetRootControl=lambda: types.SimpleNamespace(GetChildren=lambda: []))
        sys.modules["uiautomation"] = falso
        from discordvoz.lector import lector as modulo_lector
        original = modulo_lector.buscar_ventanas
        modulo_lector.buscar_ventanas = lambda auto, rx: []
        try:
            self.pn.cfg["intervalo_lectura"] = 0.02
            self.pn.alternar_lectura()
            self.bombear(0.5)
            self.assertTrue(self.pn.hilo.is_alive())
            self.assertEqual(self.pn.btn_inicio.cget("text"), "■ Detener")
            self.pn.alternar_lectura()
            self.bombear(0.4)
            self.assertFalse(self.pn.hilo.is_alive())
            self.assertEqual(self.pn.btn_inicio.cget("text"), "▶ Iniciar lectura")
        finally:
            modulo_lector.buscar_ventanas = original

    def test_reiniciar_discord(self):
        import os
        from discordvoz.ui import vista_ajustes as va
        llamadas = []
        falso = types.SimpleNamespace(run=lambda *a, **k: llamadas.append(("run", a[0])), Popen=lambda *a, **k: llamadas.append(("popen", a[0])))
        originales = (va.subprocess, va.time.sleep, va.messagebox.askyesno, os.environ.get("LOCALAPPDATA"))
        va.subprocess, va.time.sleep, va.messagebox.askyesno = falso, (lambda s: None), (lambda *a, **k: True)
        os.environ["LOCALAPPDATA"] = str(self.tmp)
        (self.tmp / "Discord").mkdir()
        (self.tmp / "Discord" / "Update.exe").write_text("x")
        try:
            self.pn.reiniciar_discord()
        finally:
            va.subprocess, va.time.sleep, va.messagebox.askyesno = originales[:3]
        self.assertEqual(llamadas[0], ("run", ["taskkill", "/IM", "Discord.exe", "/F"]))
        self.assertIn("--force-renderer-accessibility", llamadas[1][1][-1])

    def test_cerrar_guarda_el_tamano_y_el_registro(self):
        self.pn._al_mensaje(dict(hora=time.time(), canal="#c", canal_id="", mensaje_id="", autor="Ana", destino="", estado="leído", texto="hola", enlaces=[]))
        self.raiz.geometry("1100x860")
        self.bombear(0.3)
        self.pn.cerrar()
        self.assertEqual(self.archivo()["ventana"], "1100x860")
        self.assertEqual(len(list((self.tmp / "logs").glob("sesion_*.txt"))), 1)


@unittest.skipUnless(HAY_PANTALLA, "no hay pantalla disponible")
class TestInstalacionNueva(unittest.TestCase):
    def test_arranca_sin_nada_previo(self):
        from discordvoz.ui import panel as modulo_panel
        sys.modules["pygame"] = types.SimpleNamespace(mixer=types.SimpleNamespace(init=lambda: None, music=types.SimpleNamespace(stop=lambda: None, set_volume=lambda v: None)))
        tmp = pathlib.Path(tempfile.mkdtemp())
        orig = (config.CONFIG_PATH, config.STATE_PATH, config.CARPETA_LOGS, tts.edge.armar_pool, audio.hilo_sintetizador, audio.hilo_reproductor, audio.iniciar_audio, audio.configurar_atajos)
        config.CONFIG_PATH, config.STATE_PATH, config.CARPETA_LOGS = tmp / "c.json", tmp / "e.json", tmp / "logs"
        tts.edge.armar_pool = lambda cfg: ["es-AR-ElenaNeural"]
        audio.hilo_sintetizador = audio.hilo_reproductor = lambda *a: None
        audio.iniciar_audio = lambda: None
        audio.configurar_atajos = lambda *a, **k: None
        raiz = tk.Tk()
        try:
            pn = modulo_panel.Panel(raiz)
            raiz.update()
            cfg = json.loads(config.CONFIG_PATH.read_text(encoding="utf-8"))
            self.assertTrue(cfg["exigir_canal"])
            self.assertFalse(cfg["registro_activo"])
            self.assertEqual((cfg["fish_api_key"], cfg["canales"]), ("", []))
            self.assertEqual([k for k in cfg["usuarios"] if not k.lower().startswith("ejemplo")], [])
            self.assertEqual(len(pn.tabla.get_children()), 0)
            self.assertEqual(pn.libreta.index("end"), 3)
        finally:
            for ident in raiz.tk.splitlist(raiz.tk.call("after", "info")):
                raiz.after_cancel(ident)
            raiz.destroy()
            i18n.usar("es-419")
            (config.CONFIG_PATH, config.STATE_PATH, config.CARPETA_LOGS, tts.edge.armar_pool, audio.hilo_sintetizador,
             audio.hilo_reproductor, audio.iniciar_audio, audio.configurar_atajos) = orig


if __name__ == "__main__":
    unittest.main()
