# SOMAH — alimentación astrológica diaria

Este repositorio contiene exclusivamente la referencia diaria de los doce signos y el pequeño estado operativo del actualizador.

## Funcionamiento

- GitHub Actions consulta una vez por día el horóscopo diario de cada signo en español.
- La actualización programada está fijada para las 00:00 de Argentina (`03:00 UTC`).
- No se publica nada hasta validar los doce signos, la fecha y el idioma.
- `somah-daily.json` se reemplaza de forma atómica; si una consulta falla, el archivo anterior permanece intacto.
- SOMAH lee el archivo público, nunca envía fechas de nacimiento, nombres, lugares ni respuestas a la fuente.
- El cliente descarta archivos de otra fecha y vuelve automáticamente a su motor interpretativo integrado.
- La acción conserva un único snapshot Git en `main` para no acumular una versión por día. `somah-status.json` solo guarda estado operativo mínimo.

## Alertas por correo

Crear una variable del repositorio:

- `SOMAH_ALERT_EMAIL` = `mollopaulo351@gmail.com`

Crear estos secretos de Actions (no compartirlos por chat):

- `SOMAH_SMTP_USER`: cuenta Gmail que enviará los avisos.
- `SOMAH_SMTP_PASSWORD`: contraseña de aplicación de Gmail (no la contraseña normal de la cuenta).

La cuenta emisora debe tener verificación en dos pasos y una contraseña de aplicación habilitada. Si no se configuran estos secretos, GitHub seguirá marcando las ejecuciones fallidas y aplicará sus propias notificaciones según las preferencias de la cuenta, pero no se garantiza el envío al destinatario indicado.

El workflow envía un aviso cuando falla la actualización y repite el aviso en las comprobaciones diarias mientras el problema persista. Al recuperarse, envía una notificación de recuperación.

## Fuente y atribución

La referencia se obtiene de la API pública de AstroWay: https://api.astroway.info/ . Su texto es un contexto editorial para la interpretación propia de SOMAH; no se muestra literalmente como respuesta final. El enlace de atribución está disponible en la sección existente «Cómo funciona» de SOMAH.

## Primera ejecución

Después de crear el repositorio público `bantuallapps-spec/somah-daily-feed`, subir estos archivos a `main` y ejecutar manualmente el workflow `Refresh SOMAH daily horoscope` una vez. La app usa el modo de respaldo hasta que exista un archivo diario válido.
