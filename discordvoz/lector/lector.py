"""El Lector: vigila las ventanas de Discord y decide qué mensajes se leen, con qué voz y cuándo."""
import threading
import time

from ..audio import PAUSADO, Msg, encolar
from ..texto import canal_corto, canal_permitido, clave_autor, limpiar_texto, mismo_autor_seguido, nombre_hablado
from .uia import (RE_ID_MSG, autor_rapido, buscar_lista, buscar_ventanas, destino_desde_etiqueta, es_id_pendiente,
                  etiqueta_de, leer_mensaje, ultimos_hijos, ventana_minimizada)
from ..i18n import tr


class Fuente:
    """Estado de lectura de UNA ventana de Discord (la app o una pestaña del navegador)."""

    def __init__(self, win):
        self.win = win
        self.titulo = ""
        self.lst = None
        self.canal = None
        self.listo = False
        self.max_id = 0
        self.autor_prev = None
        self.prox_busqueda = 0.0
        self.estado = ""


class Lector:
    """Vigila las ventanas de Discord y manda a la cola lo que hay que leer.
    Los callbacks (on_usuario, on_canal, on_estado) se llaman desde el hilo del lector."""

    def __init__(self, cfg, voces, msg_q, detener=None, on_usuario=None, on_canal=None, on_estado=None,
                 on_mensaje=None):
        self.cfg, self.voces, self.msg_q = cfg, voces, msg_q
        self.detener = detener or threading.Event()
        self.on_usuario = on_usuario or (lambda a: None)
        self.on_canal = on_canal or (lambda c: None)
        self.on_estado = on_estado or print
        self.on_mensaje = on_mensaje or (lambda info: None)
        self.auto = None
        self.fuentes = {}
        self.recientes = {}          # ids ya procesados (evita leer dos veces el mismo canal abierto en 2 ventanas)
        self.leidos_hace_poco = {}   # (autor, texto) -> hora: red de seguridad contra lecturas dobles
        self.autor_hablado = None
        self.t_nombre = 0.0
        self._ultimo_estado = None
        self._ultimo_aviso = 0.0

    def correr(self):
        import contextlib
        import uiautomation as auto

        self.auto = auto
        ctx = contextlib.nullcontext()
        if threading.current_thread() is not threading.main_thread():
            ctx = auto.UIAutomationInitializerInThread()  # COM propio para este hilo
        prox_ventanas = 0.0
        with ctx:
            while not self.detener.is_set():
                self.detener.wait(self.cfg["intervalo_lectura"])
                ahora = time.time()
                try:
                    if ahora >= prox_ventanas:
                        self._actualizar_ventanas()
                        prox_ventanas = ahora + 2
                    for f in list(self.fuentes.values()):
                        self._leer_fuente(f)
                    self._informar()
                except Exception as e:  # un fallo puntual no debe matar al lector
                    if ahora - self._ultimo_aviso > 8:
                        print(f"⚠ {e}")
                        self._ultimo_aviso = ahora

    def _actualizar_ventanas(self):
        vivos = set()
        for w in buscar_ventanas(self.auto, self.cfg["regex_titulo_ventana"]):
            try:
                h = w.NativeWindowHandle
                titulo = w.Name or ""
            except Exception:
                continue
            vivos.add(h)
            f = self.fuentes.get(h)
            if f is None:
                f = self.fuentes[h] = Fuente(w)
            f.win, f.titulo = w, titulo
        for h in list(self.fuentes):
            if h not in vivos:
                del self.fuentes[h]

    def _leer_fuente(self, f):
        cfg, ahora = self.cfg, time.time()
        if f.lst is None:
            if ahora < f.prox_busqueda:
                return
            f.lst, f.listo = buscar_lista(self.auto, f.win, cfg["regex_lista_mensajes"]), False
            if f.lst is None:
                f.prox_busqueda = ahora + 3  # buscar en todo el árbol es lento: no insistir cada vuelta
                f.estado = tr("sin canal abierto")
                return
        try:
            nombre = f.lst.Name
            if nombre != f.canal:
                f.canal, f.listo, f.max_id = nombre, False, 0
                self.on_canal(canal_corto(nombre))
            if not canal_permitido(cfg, nombre):
                f.listo = False  # al volver a un canal permitido se memoriza lo que haya, sin leer el historial
                sin_elegir = cfg.get("exigir_canal") and not cfg.get("canales")
                f.estado = tr("{canal} ({motivo})", canal=canal_corto(nombre),
                              motivo=tr("elige un canal en Ajustes") if sin_elegir else tr("no seleccionado"))
                return
            items = ultimos_hijos(f.lst, cfg["ultimos_a_revisar"])
        except Exception:
            f.lst, f.prox_busqueda = None, ahora + 1  # el control caducó (cambio de canal / re-render)
            return
        f.estado = tr("{canal} (leyendo)", canal=canal_corto(nombre))

        entradas = []
        for it in items:
            try:
                m = RE_ID_MSG.match(it.AutomationId or "")
            except Exception:
                continue
            if m:
                entradas.append((int(m.group(2)), it))
        if not entradas:
            return

        if not f.listo:  # al abrir un canal NO se lee el historial: solo se memoriza lo que ya hay
            f.max_id = max((i for i, _ in entradas if not es_id_pendiente(i)), default=0)
            ultimo = None
            for _, it in entradas:
                a = autor_rapido(it)
                if a:
                    ultimo = a
                    self.on_usuario(a)
            f.autor_prev, self.autor_hablado = ultimo, None
            f.listo = True
            return

        for i, it in sorted((e for e in entradas if e[0] > f.max_id), key=lambda e: e[0]):
            if es_id_pendiente(i):  # tu propio mensaje "enviándose": se leerá cuando llegue con su id real
                continue
            f.max_id = max(f.max_id, i)
            self._procesar(f, it)

    def _procesar(self, f, it):
        cfg = self.cfg
        try:
            aid = it.AutomationId or ""
            autor, texto, enlaces = leer_mensaje(it, cfg)
        except Exception:
            return
        if aid in self.recientes:
            return
        self.recientes[aid] = True
        if len(self.recientes) > 2000:
            for k in list(self.recientes)[:500]:
                del self.recientes[k]

        autor = autor or f.autor_prev or tr("desconocido")
        a_ant, f.autor_prev = f.autor_prev, autor
        self.on_usuario(autor)

        destino_real = destino_desde_etiqueta(etiqueta_de(it))
        m_id = RE_ID_MSG.match(aid)

        def anotar(estado):  # registro de todo mensaje nuevo, se lea o no
            try:
                self.on_mensaje({
                    "hora": time.time(), "canal": canal_corto(f.canal or ""),
                    "canal_id": m_id.group(1) or "" if m_id else "", "mensaje_id": m_id.group(2) if m_id else "",
                    "autor": autor, "destino": destino_real or "", "estado": estado,
                    "texto": texto, "enlaces": list(enlaces),
                })
            except Exception as e:  # un fallo del registro nunca debe frenar la lectura
                print(tr("⚠ No se pudo anotar el mensaje en el registro: {e}", e=e))

        if PAUSADO.is_set():
            return anotar("omitido: en pausa")
        if clave_autor(autor) in cfg["ignorar_usuarios"]:
            return anotar("omitido: usuario ignorado")
        limpio = limpiar_texto(texto, cfg)
        if not limpio:
            return anotar("omitido: sin texto que leer")
        if len(limpio) > cfg["max_caracteres"]:
            return anotar("omitido: demasiado largo")

        ahora = time.time()
        ventana = cfg.get("ignorar_repetido_segundos", 4)
        if ventana:
            clave_rep = (clave_autor(autor), limpio.casefold())
            if ahora - self.leidos_hace_poco.get(clave_rep, 0) < ventana:
                return anotar("omitido: repetido hace pocos segundos")
            self.leidos_hace_poco = {k: t for k, t in self.leidos_hace_poco.items() if ahora - t < 60}
            self.leidos_hace_poco[clave_rep] = ahora
        perfil = self.voces.para(autor)
        destino = destino_real if cfg.get("decir_respuesta", True) else None
        seguido = mismo_autor_seguido(autor, a_ant, self.autor_hablado)
        lim = cfg["repetir_nombre_tras_segundos"]
        if seguido and lim and ahora - self.t_nombre > lim:
            seguido = False
        decir = cfg["decir_nombres"] and not seguido
        if decir:
            self.t_nombre = ahora
        quien = nombre_hablado(autor, perfil)
        if destino:
            a_quien = nombre_hablado(destino, {"leer_como": self.voces._override(destino).get("leer_como")})
            if decir:
                final = cfg["formato_nombre"].format(nombre=tr("{quien} respondiendo a {destino}", quien=quien, destino=a_quien), texto=limpio)
            else:
                final = tr("respondiendo a {destino}: {texto}", destino=a_quien, texto=limpio)
        else:
            final = cfg["formato_nombre"].format(nombre=quien, texto=limpio) if decir else limpio
        self.autor_hablado = autor
        print(f"🔊 {autor!r}{'' if decir else ' (sin nombre)'}: {limpio}")
        anotar("leído")
        encolar(self.msg_q, Msg(ahora, final, perfil), cfg["max_cola"])

    def _informar(self):
        partes = []
        for f in self.fuentes.values():
            tipo = tr("App") if f.titulo.rstrip().endswith("Discord") else tr("Navegador")
            est = f.estado or tr("buscando canal…")
            if ventana_minimizada(f.win):
                est += tr(" [minimizada: puede no leer]")
            partes.append(f"{tipo}: {est}")
        texto = " | ".join(partes) or tr("Esperando la ventana de Discord…")
        if texto != self._ultimo_estado:
            self._ultimo_estado = texto
            self.on_estado(texto)


def escanear(cfg, voces, msg_q):
    Lector(cfg, voces, msg_q).correr()
