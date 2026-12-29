# Cómo contribuir

¡Gracias por querer ayudar! Esto es una beta abierta y cualquier aporte cuenta: probar, reportar, proponer, programar.

## Reportar un problema o proponer una mejora

Abre un *Issue* y elige la plantilla. Cuanto más detalle (versión de Windows y de Python, 32/64 bits, app o navegador,
salida de la consola), más fácil es ayudarte. **No pegues claves ni capturas con datos de otras personas.**

## Programar

1. Haz un *fork* y crea una rama para tu cambio.
2. Prepara el entorno: `python -m venv .venv` y `.venv\Scripts\python.exe -m pip install -r requirements.txt`.
3. Haz tus cambios y **añade o ajusta pruebas** en `tests/`.
4. Ejecuta las pruebas: `python -m unittest discover -s tests` (las de la ventana se saltan solas si no hay pantalla).
5. Abre un *Pull Request* explicando qué cambia y por qué.

### Reglas del proyecto

- **Cero secretos y cero datos personales:** nada de claves, IDs de voces reales ni nombres reales de personas o
  servidores, ni en el código ni en las pruebas (usa nombres de ejemplo como *Ana* y *Beto*).
- **Cada cosa en su sitio:** lee [`docs/arquitectura.md`](docs/arquitectura.md). Lo que depende de la página de Discord va en
  `discordvoz/lector/uia.py`; cada motor de voz tiene su archivo en `discordvoz/tts/`.
- **Seguro por defecto:** una instalación nueva no debe leer ni guardar nada sin que la persona lo decida.
- **Texto en español** (nombres, comentarios y mensajes al usuario), como el resto del proyecto.
- Si tocas algo que envía texto a internet, dilo en el PR y actualiza el apartado de privacidad del README.

## Traducciones

Lee [docs/idiomas.md](docs/idiomas.md). En el código, todo texto visible va dentro de `tr("texto en español")`; si añades
uno, agrégalo también a `discordvoz/locales/en-US.json` (las pruebas lo comprueban).

## Código de conducta

Sé amable y respetuoso. Este proyecto trata sobre chats de personas reales: la privacidad y el consentimiento de los
demás van primero.
