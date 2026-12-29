# DiscordVoz

**Español** · [English](#english)

Lector de voz **en tiempo real** para el chat de **Discord** en **Windows**: lee en voz alta los mensajes de un canal
y le da a cada persona su propia voz.

![Panel de voces](docs/img/panel-voces.png)

> **Estado: beta abierta.** Buscamos gente que lo pruebe y nos cuente qué falla y qué le falta.
> Mira [Cómo ayudar](#cómo-ayudar).

## Qué hace

- Lee los mensajes nuevos de **un canal que tú eliges**, sin que tengas que mirar el chat.
- Una **voz distinta para cada persona** (automática), o una voz **fija** que tú elijas, incluidas voces de personajes
  con [Fish Audio](https://fish.audio) y voces de Windows (SAPI).
- Dice el nombre solo cuando cambia quien escribe, avisa cuando un mensaje es una respuesta, lee los pings como
  nombres y se salta enlaces y textos largos.
- Habla algo rápido para seguir un chat movido. Volumen de 0 a 200 %, atajos de teclado, tema oscuro y claro.
- Funciona con la **app de escritorio** de Discord y con Discord en el **navegador**.
- Registro de mensajes opcional (para moderación), **apagado por defecto**.

## Qué NO hace

- **No usa tu token ni tu contraseña** y no se conecta a Discord: no es un «self-bot». Solo lee lo que Discord ya
  muestra en la ventana, con la misma función de accesibilidad (Microsoft UI Automation) que usan los lectores de pantalla.
- No escribe mensajes por ti, no abre puertos y no recibe órdenes de nadie.

## Privacidad y seguridad (léelo antes de usarlo)

| Servicio | Cuándo se usa | Qué recibe |
|---|---|---|
| Voces de Microsoft Edge | Siempre, en las voces automáticas | El texto que se va a leer |
| Fish Audio | Solo si le pones una voz de Fish a alguien (con tu clave) | El texto de los mensajes de esa persona |
| Voces de Windows / Loquendo | Si eliges una voz `sapi:` | Nada: se generan en tu PC |

- **No lo uses con privados ni con información sensible.** Hasta que no elijas un canal en *Ajustes*, no lee nada.
- Tu clave de Fish Audio, si la usas, queda en `config_neural.json` en **tu** PC. Ese archivo está en `.gitignore`:
  **nunca lo subas ni lo compartas**, y no uses uno que te haya pasado otra persona.
- El programa solo envía tu clave a `api.fish.audio`; cualquier otra dirección se rechaza.
- Hay un tope de texto por minuto hacia Fish Audio para proteger tu saldo.
- Si encuentras un fallo de seguridad, lee [SECURITY.md](SECURITY.md).

## Instalación (resumen)

La forma recomendada es descargar `DiscordVoz_para_compartir.zip` desde la pestaña **Releases** y comprobar su código
SHA-256 (se publica en las notas de cada versión). La guía completa, con capturas y solución de problemas, está en
[`docs/Guia_DiscordVoz.docx`](docs/Guia_DiscordVoz.docx).

1. Instala **Python 3.12 o más nuevo** desde [python.org](https://www.python.org/downloads/) (marca *Add python.exe to PATH*).
2. Abre una terminal en la carpeta del programa y ejecuta:
   ```powershell
   python -m venv .venv
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
3. Comprueba que todo quedó instalado (`tkinter` viene con Python):
   ```powershell
   .venv\Scripts\python.exe -c "import tkinter, uiautomation, edge_tts, pygame, keyboard; print('Todo en orden')"
   ```
4. Crea el acceso directo del escritorio (una sola vez) y ábrelo:
   ```powershell
   .venv\Scripts\python.exe crear_acceso_directo.py
   ```
   O abre el panel directamente: `.venv\Scripts\pythonw.exe panel_voces.py`.

> Si Windows 11 bloquea un `.bat` descargado (Control inteligente de aplicaciones), usa el acceso directo del paso 4.

## Uso rápido

1. Abre Discord en el canal que quieres escuchar y déjalo a la vista (no minimizado).
2. Abre DiscordVoz y pulsa **▶ Iniciar lectura**.
3. En **⚙ Ajustes**, elige el canal en *Leer solo el canal*.
4. En **🎙 Voces**, elige a una persona para darle una voz fija; **🔊 Probar** la reproduce.

![Ajustes](docs/img/panel-ajustes.png)

## Voces

Cada voz se escribe con un prefijo que decide qué motor la genera:

| Voz | Motor | Notas |
|---|---|---|
| `es-AR-TomasNeural` | Edge | Gratis, en línea. Es la voz por defecto. |
| `fish:ID` (o solo el ID) | Fish Audio | En línea, con tu clave. El panel muestra el nombre de la voz, no el ID. |
| `sapi:Microsoft Sabina` | Voces de Windows | Locales, sin internet. |
| `loquendo:Jorge` | Loquendo (vía SAPI) | **Experimental.** Ver la nota de abajo. |
| `xtts:C:/voces/goku.wav` | XTTS | Clonación local; necesita una GPU NVIDIA. Sin probar. |

**Sobre Loquendo:** es un programa comercial descontinuado que **no se incluye ni se distribuye aquí**, y no ayudamos
a conseguirlo. Si ya tienes una copia legítima instalada, es de 32 bits y necesita **Python de 32 bits**
(detalles en el Apéndice D de la guía). Esta función se probó con una simulación, no con Loquendo real.

## Idiomas

El panel está en **español (España)**, **español (Latinoamérica)**, **inglés (EE. UU.)** e **inglés (Reino Unido)**.
Se cambia en la pestaña **🌐 Idioma** y cambia los textos, las frases que se leen en voz alta y las voces automáticas.
La primera vez se elige según el idioma de tu Windows.

**Puedes añadir tu propio idioma** desde esa pestaña, sin programar: [cómo hacerlo](docs/idiomas.md).

> La lectura de Discord **en inglés** todavía no se ha comprobado con un Discord real: si algo falla, cuéntanoslo.
> La guía en Word y esta documentación están en español.

## Límites conocidos

- Necesita que Discord esté **a la vista**: minimizado no funciona, y si otra ventana lo tapa puede dejar de leer
  (el botón *Reiniciar Discord* en Ajustes ayuda). Tampoco lee un canal mientras estás en otro.
- Reconoce a las personas por **el nombre que se ve en el chat**, que no es único: otra persona puede ponerse el mismo.
- Las voces de Edge usan un servicio no oficial de Microsoft que puede dejar de funcionar sin aviso.
- Depende de cómo muestra Discord su ventana; si Discord cambia su diseño, puede hacer falta una actualización.

## Cómo ayudar

Es una beta abierta y tu opinión nos sirve mucho.

- **Pruébalo** y cuéntanos cómo te fue en la pestaña **Issues**: hay plantillas para *reportar un problema* y para
  *proponer una mejora*.
- Al reportar un problema incluye: versión de Windows, versión de Python (y si es de 32 o 64 bits), si usas la app o el
  navegador, qué pasó y qué esperabas, y lo que salga en la consola
  (`.venv\Scripts\python.exe discord_voz_neural.py` la muestra).
- **No pegues claves ni capturas con mensajes o nombres de otras personas** sin su permiso.
- ¿Quieres programar? Lee [CONTRIBUTING.md](CONTRIBUTING.md).

## Estructura y pruebas

El código está en la carpeta [`discordvoz/`](discordvoz/), dividido por responsabilidades (motores de voz con un
«router», lectura de la ventana, interfaz…). Explicación y cómo añadir un motor de voz nuevo:
[`docs/arquitectura.md`](docs/arquitectura.md).

```powershell
python -m unittest discover -s tests
```

(Las pruebas de la ventana necesitan pantalla; si no la hay, se saltan solas.)

## Créditos

- **Programación, diseño técnico y documentación:** [Claude](https://claude.ai) (Anthropic).
- **Idea, funciones pedidas y pruebas:** quien mantiene este repositorio.
- Piezas de terceros (se instalan aparte, no se incluyen): [uiautomation](https://pypi.org/project/uiautomation/) (Apache-2.0),
  [edge-tts](https://pypi.org/project/edge-tts/) (LGPL-3.0), [pygame-ce](https://pypi.org/project/pygame-ce/) (LGPL-2.1) y
  [keyboard](https://pypi.org/project/keyboard/) (MIT). Voces en línea de Microsoft Edge y [Fish Audio](https://fish.audio).

## Aviso legal

DiscordVoz **no está afiliado, respaldado ni patrocinado por Discord Inc.** «Discord» es una marca de su titular. Discord
puede tener normas sobre herramientas de terceros: revísalas y úsalo bajo tu responsabilidad y respetando las normas de
cada servidor. «Loquendo» y «Fish Audio» son marcas de sus respectivos titulares. No uses la voz de otra persona sin su
permiso.

## Licencia

[MIT](LICENSE).

---

## English

DiscordVoz reads the messages of one Discord channel **aloud, in real time**, on **Windows**, with a different voice for
each person. It only reads what the Discord window already shows (no token, no self-bot). Message text is sent to
Microsoft Edge's voice service (and to Fish Audio only for voices you set up with your own key). It is not affiliated
with Discord. **Open beta:** please report problems and ideas in *Issues* (English is welcome).

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\pythonw.exe panel_voces.py
```

Open the **🌐** tab to switch to English (US or UK) or [add your own language](docs/idiomas.md#english).
Reading an English-language Discord client has not been verified yet. Code written by Claude (Anthropic); idea and
testing by the repository maintainer.
