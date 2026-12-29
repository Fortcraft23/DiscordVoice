# Cambios

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/).

## [2.0.0] — 2026-12-16

Primera versión pública (beta).

### Añadido
- Cuatro idiomas (español de España y de Latinoamérica, inglés de EE. UU. y del Reino Unido) y la posibilidad de añadir
  idiomas propios; las voces automáticas y las frases habladas siguen el idioma elegido.
- Lectura en tiempo real de un canal de Discord (app de escritorio o navegador) con una voz distinta por persona.
- Voces fijas por persona: Edge, Fish Audio (con nombre visible en la lista), voces de Windows (SAPI) y Loquendo
  (experimental), XTTS (sin probar).
- Panel con tema oscuro y claro, buscador, filtros, volumen de 0 a 200 %, silenciar y atajos de teclado globales.
- Elección de canal, lectura de varias ventanas a la vez y botón para reiniciar Discord en «modo segundo plano».
- Registro de mensajes para moderación (opcional y apagado por defecto).
- Aviso de respuestas («X respondiendo a Y»), lectura de pings como nombres, filtro de enlaces y textos largos.
- Guía de instalación y uso en Word, y paquete listo para compartir con comprobación SHA-256.

### Seguridad
- No se lee nada hasta elegir un canal; el registro de mensajes viene apagado.
- La clave de Fish Audio solo se envía a `api.fish.audio`, con un tope de texto por minuto.
- Los mensajes enormes no pueden atascar la limpieza de texto; el archivo de voces asignadas tiene tope de tamaño.
