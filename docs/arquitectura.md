# Arquitectura

```
Celular (wifi) ──HTTP──▶ app: FastAPI (API + web Vue compilada) ──▶ db: PostgreSQL
```

- **Un solo contenedor para API y web:** un origen, sin CORS ni servidor web adicional.
- **Solo red de casa:** el puerto se publica únicamente en `LAN_IP`. PostgreSQL no publica ninguno.
- **Aislada:** proyecto Compose, red, volumen y límites de memoria propios.
- **Un solo proceso:** los avisos en tiempo real se comparten en memoria, sin Redis. No aumentar los procesos de uvicorn.

## Acceso

1. Mientras no haya integrantes, la web muestra el asistente: nombres, administrador y su contraseña. Funciona una sola vez.
2. Los demás eligen su nombre y crean su contraseña la primera vez.
3. Cada dispositivo queda recordado 180 días, renovables con el uso.

Contraseñas con Argon2; de las sesiones solo se guarda el hash. Tras 5 intentos fallidos, espera de un minuto.
Se rechazan escrituras que vengan de otras páginas web.

| Acción | Integrante | Administrador |
|---|:-:|:-:|
| Ver la lista, pedir y editar pendientes | ✅ | ✅ |
| Eliminar un pendiente | Solo los suyos | ✅ |
| Marcar como comprado o deshacerlo | ❌ | ✅ |
| Cambiar su contraseña | ✅ | ✅ |
| Agregar, renombrar o quitar integrantes | ❌ | ✅ |
| Restablecer contraseñas | ❌ | ✅ |
| Nombrar o quitar administradores | ❌ | ✅ |

Siempre queda al menos un administrador: nadie puede quitarse ese rol a sí mismo. Quitar a alguien lo desactiva, para que el historial conserve su nombre.

## Riesgos aceptados

- **HTTP sin cifrar:** alguien dentro del wifi con conocimientos podría interceptar una contraseña. No uses una que ya tengas en otro sitio.
- **Nombres sin contraseña:** cualquiera en el wifi puede reclamar un nombre que aún no haya entrado. El administrador puede restablecerlo.

Para abrirla a Internet harían falta HTTPS, `COOKIE_SECURE=true` y volver a evaluar estos dos puntos.

## Datos

- `members`: integrantes, color, rol y contraseña.
- `sessions`: dispositivos con sesión iniciada.
- `categories`: nombre, icono y orden. Las ocho iniciales las crea la migración.
- `items`: productos, con quién y cuándo los pidió, editó, compró o eliminó. Un producto con fecha de compra pertenece al historial; no hace falta otra tabla.

## Lista

- El celular elige el identificador del producto: si se reintenta tras un corte, no se duplica.
- Se genera con `crypto.getRandomValues`, porque `crypto.randomUUID` no existe en páginas HTTP.
- Los pendientes no caducan: siguen en la lista hasta que un administrador los marca como comprados.
- Si dos administradores marcan lo mismo, queda la primera como compradora.
- Lo comprado sigue visible 24 horas para poder deshacerlo. Después solo queda guardado como historial.
- Eliminar solo oculta el producto, para poder deshacer.
- Si dos personas editan a la vez, vale lo último guardado.

## Cambios instantáneos

- `/api/events` (Server-Sent Events) solo avisa "algo cambió" tras cada escritura correcta; cada celular vuelve a pedir lo que muestra.
- Al desbloquear el celular se abre una conexión nueva. Como red de seguridad, se consulta también cada minuto.

## Historial

- Muestra todas las compras por día, con búsqueda que ignora mayúsculas y tildes.
- "Pedir" crea un producto nuevo con los mismos datos y la misma foto, a nombre de quien lo pide.

## Fotos

- El celular reduce la foto a 1280 px antes de enviarla. El servidor la vuelve a codificar en JPEG: así comprueba que es una imagen y elimina la ubicación.
- Se guardan en PostgreSQL, para que una sola copia de seguridad lo incluya todo.
- Verlas requiere sesión. Las que no llegaron a usarse se borran pasado un día.

El esquema cambia solo mediante migraciones (`backend/migrations`), que se aplican al arrancar.

## Etapas

1. ✅ Base y Docker
2. ✅ Familia y acceso
3. ✅ Lista: agregar, editar, eliminar, comprar y filtrar
4. ✅ Tiempo real, historial y fotos
5. Copias de seguridad y puesta a punto
6. Extras: productos frecuentes, modo oscuro
