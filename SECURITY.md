# Seguridad

## Cómo reportar una vulnerabilidad

**No abras un Issue público** con los detalles. Usa el reporte privado de GitHub: pestaña **Security** →
**Report a vulnerability** (si no aparece, abre un Issue público pidiendo un contacto privado, **sin** dar detalles).

## Qué nos interesa especialmente

- Cualquier forma de que se filtre o se envíe a otro sitio la clave de Fish Audio.
- Que el programa lea o guarde mensajes sin que la persona lo haya decidido (por ejemplo, de privados).
- Que el texto de un mensaje de Discord pueda hacer que el programa ejecute algo o escriba fuera de su carpeta.
- Que una configuración ajena (`config_neural.json`) pueda dañar a quien la use.

## Lo que ya hace el programa

- No usa tu token de Discord y no se conecta a Discord: solo lee la ventana.
- Exige elegir un canal antes de leer; el registro de mensajes viene apagado.
- Solo envía la clave a `api.fish.audio` y limita el texto por minuto.
- No ejecuta nada que venga del chat y no usa archivos con nombres sacados de los mensajes.

## Si subiste una clave por error

Bórrala en el servicio (Fish Audio) y crea otra **de inmediato**: borrar el archivo del repositorio no basta, porque
el historial de Git lo conserva.
