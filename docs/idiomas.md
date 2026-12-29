# Idiomas

## Añadir tu idioma (sin programar)

1. Abre DiscordVoz → pestaña **🌐 Idioma** → **Crear plantilla**. Escribe el código (`fr`, `pt-BR`, `de`…) y el nombre.
2. Se crea `idiomas/<código>.json` con todos los textos en inglés.
3. Ábrelo con el Bloc de notas y traduce **lo que está a la derecha de los dos puntos**. No cambies lo de la izquierda,
   ni las palabras entre llaves (`{n}`, `{nombre}`…): si cambian, esa frase se muestra en inglés.
4. En `_meta` puedes ajustar `voces` (idiomas de voz de Edge, p. ej. `["fr-"]`) y `voces_primero` (`["fr-FR"]`).
5. Guarda (como UTF-8) y pulsa **Recargar idiomas**.

Si quieres que venga incluido para todos, envía ese archivo en un *Pull Request* a `discordvoz/locales/`.

## English

Open DiscordVoz → **🌐** tab → **Create template**, enter a code (`fr`, `pt-BR`…) and a name. Translate the text on the
**right** of each colon in `idiomas/<code>.json`; keep the keys and the `{placeholders}` unchanged. Save as UTF-8 and
press **Reload languages**. To share it with everyone, send the file in a Pull Request to `discordvoz/locales/`.
