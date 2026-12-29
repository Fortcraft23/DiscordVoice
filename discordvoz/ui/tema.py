"""Colores (tema oscuro y claro) e icono de la ventana."""
import tkinter as tk


TEMAS = {
    "oscuro": dict(fondo="#1e1f22", tarjeta="#2b2d31", campo="#383a40", texto="#dbdee1", suave="#949ba4",
                   acento="#5865f2", acento2="#4752c4", ok="#23a55a", aviso="#f0b232", mal="#f23f43",
                   mal2="#c93538", borde="#3f4147", boton="#404249", boton2="#4e5058",
                   fish="#4fc3f7", fija="#c3a6ff", franja="#2f3136"),
    "claro": dict(fondo="#f2f3f5", tarjeta="#ffffff", campo="#f2f3f5", texto="#2e3338", suave="#6b7078",
                  acento="#5865f2", acento2="#4752c4", ok="#1a8f4b", aviso="#a86a00", mal="#d83c3e",
                  mal2="#b52f31", borde="#d4d7dc", boton="#e3e5e8", boton2="#d4d7dc",
                  fish="#0277bd", fija="#7b3fe4", franja="#f7f8f9"),
}


def crear_icono(tam=64, color="#5865f2"):
    """Icono de la ventana dibujado a mano (círculo con barras de ecualizador); no necesita ningún archivo."""
    img = tk.PhotoImage(width=tam, height=tam)
    r = tam / 2 - 1
    for y in range(tam):
        dy = y + 0.5 - tam / 2
        if abs(dy) <= r:
            dx = (r * r - dy * dy) ** 0.5
            img.put(color, to=(int(tam / 2 - dx), y, int(tam / 2 + dx) + 1, y + 1))
    ancho, hueco = tam * 0.085, tam * 0.045
    alturas = (0.22, 0.42, 0.62, 0.42, 0.28)
    x = tam / 2 - (len(alturas) * ancho + (len(alturas) - 1) * hueco) / 2
    for a in alturas:
        alto = tam * a
        img.put("#ffffff", to=(int(x), int(tam / 2 - alto / 2), int(x + ancho) + 1, int(tam / 2 + alto / 2)))
        x += ancho + hueco
    return img
