"""Acceso a la ventana de Discord con Microsoft UI Automation: encontrar la lista de mensajes y leer cada mensaje.
Es la ÚNICA parte que depende de cómo está hecha la página de Discord: si Discord cambia, se ajusta aquí."""
import re


RE_ID_MSG = re.compile(r"^chat-messages-(?:(\d+)-)?(\d+)$")


def buscar_ventana(auto):
    w = auto.WindowControl(searchDepth=1, ClassName="Chrome_WidgetWin_1", RegexName=r".*Discord$")
    return w if w.Exists(0, 0) else None


def buscar_lista(auto, win, regex):
    lst = auto.ListControl(searchFromControl=win, RegexName=regex)
    return lst if lst.Exists(0, 0) else None


def ultimos_hijos(lst, n):
    res, c = [], lst.GetLastChildControl()
    while c and len(res) < n:
        res.append(c)
        c = c.GetPreviousSiblingControl()
    res.reverse()
    return res


def texto_de(ctl, prof=0, enlaces=None):
    """Texto visible de un control y si contiene enlaces (que no se leen).
    Si se pasa una lista en 'enlaces', ahí se anota el texto de cada enlace (para el registro)."""
    partes, enlace = [], False
    for ch in ctl.GetChildren():
        tipo = ch.ControlTypeName
        if tipo == "HyperlinkControl":
            enlace = True
            if enlaces is not None:
                t_enl, _ = texto_de(ch, prof + 1)
                enlaces.append((t_enl or ch.Name or "").strip())
        elif tipo == "ImageControl":
            pass
        elif tipo == "TextControl":
            partes.append(ch.Name or "")
        elif prof < 12:
            t, e = texto_de(ch, prof + 1, enlaces)
            if not t and not e and ch.Name:  # p. ej. un @ping: el botón guarda el texto en su propio nombre
                t = f" {ch.Name} "
            partes.append(t)
            enlace = enlace or e
    return "".join(partes), enlace


RE_ETIQUETA_SERVIDOR = re.compile(r"\s+(?:Etiqueta del servidor|Server Tag|Tag do servidor)\s*:.*$", re.I)


RE_RESPUESTA = re.compile(r"\s+(?:respondiendo a|replying to|em resposta a|en réponse à|antwort an)\s+(.+)$", re.I)


def _lado_izquierdo(etiqueta):
    return etiqueta.split(" , ", 1)[0] if " , " in etiqueta else None


def autor_desde_etiqueta(etiqueta):
    """'Ana Etiqueta del servidor: XYZ respondiendo a Beto , Hola , 19:25' -> 'Ana'."""
    izq = _lado_izquierdo(etiqueta)
    if izq is None:
        return None
    m = RE_RESPUESTA.search(izq)
    if m:
        izq = izq[:m.start()]
    return RE_ETIQUETA_SERVIDOR.sub("", izq).strip() or None


def destino_desde_etiqueta(etiqueta):
    """A quién responde el mensaje ('... respondiendo a Beto , ...' -> 'Beto'), o None si no es una respuesta."""
    m = RE_RESPUESTA.search(_lado_izquierdo(etiqueta) or "")
    if not m:
        return None
    return RE_ETIQUETA_SERVIDOR.sub("", m.group(1)).strip() or None


def etiqueta_de(item):
    """Etiqueta accesible del mensaje ('Autor , texto , hora'), o '' si no la hay."""
    try:
        for ch in item.GetChildren():
            n = ch.Name or ""
            if " , " in n:
                return n
    except Exception:
        pass
    return ""


def leer_mensaje(item, cfg):
    """Devuelve (autor|None, texto, [textos de enlaces]) de un <li> de mensaje.
    Es la única parte que depende del HTML de Discord: si cambia, se ajusta aquí (o en el JSON)."""
    p_usuario, p_contenido = cfg["prefijo_id_usuario"], cfg["prefijo_id_contenido"]
    saltar = ("message-reply-context", "message-accessories", "message-timestamp")
    res = {"autor": None, "texto": "", "enlaces": []}

    def recorrer(ctl, prof=0):
        if prof > 10:
            return
        for ch in ctl.GetChildren():
            aid = ch.AutomationId or ""
            if aid.startswith(p_contenido):
                t, _ = texto_de(ch, enlaces=res["enlaces"])
                res["texto"] += t
            elif aid.startswith(p_usuario):
                if res["autor"] is None:
                    t, _ = texto_de(ch)
                    res["autor"] = (t or ch.Name or "").strip() or None
            elif aid.startswith(saltar):
                continue
            else:
                recorrer(ch, prof + 1)

    recorrer(item)
    # La etiqueta del primer grupo ("Autor , texto , hora") tiene el mismo formato en todos los mensajes,
    # tengan o no cabecera, así que el autor sale siempre escrito igual. El id de usuario queda de respaldo.
    try:
        for ch in item.GetChildren():
            autor = autor_desde_etiqueta(ch.Name or "")
            if autor:
                res["autor"] = autor
                break
    except Exception:
        pass
    if res["autor"]:
        res["autor"] = re.sub(r"\s+", " ", res["autor"]).strip()
    return res["autor"], res["texto"], res["enlaces"]


def buscar_ventanas(auto, regex_titulo):
    """Ventanas de Chromium (app de Discord o navegador) cuyo título menciona Discord."""
    res = []
    for w in auto.GetRootControl().GetChildren():
        try:
            if w.ClassName == "Chrome_WidgetWin_1" and re.search(regex_titulo, w.Name or ""):
                res.append(w)
        except Exception:
            continue
    return res


def ventana_minimizada(win):
    try:
        import ctypes

        return bool(ctypes.windll.user32.IsIconic(win.NativeWindowHandle))
    except Exception:
        return False


def autor_rapido(item):
    """Autor de un mensaje mirando solo su etiqueta (barato; sirve para llenar la lista de usuarios)."""
    try:
        for ch in item.GetChildren():
            a = autor_desde_etiqueta(ch.Name or "")
            if a:
                return re.sub(r"\s+", " ", a).strip()
    except Exception:
        pass
    return None


def es_id_pendiente(i):
    """Al enviar, Discord muestra tu mensaje con un id provisional que el cliente inventa a partir de la hora;
    sus 22 bits bajos son siempre 0 (en un id real casi nunca). Luego lo cambia por el id verdadero."""
    return i % (1 << 22) == 0
