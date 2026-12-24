# Arquitectura

```
Celular (wifi) ──HTTP──▶ app: FastAPI (API + web Vue compilada) ──▶ db: PostgreSQL
```

- **Un solo contenedor para API y web:** un origen, sin CORS ni servidor web adicional.
- **Solo red de casa:** el puerto se publica únicamente en `LAN_IP`. PostgreSQL no publica ninguno.
- **Aislada:** proyecto Compose, red, volumen y límites de memoria propios.
- **Un solo proceso:** los avisos en tiempo real (etapa 4, SSE) se compartirán en memoria, sin Redis.

## Acceso

1. Mientras no haya integrantes, la web muestra el asistente: nombres, administrador y su contraseña. Funciona una sola vez.
2. Los demás eligen su nombre y crean su contraseña la primera vez.
3. Cada dispositivo queda recordado 180 días, renovables con el uso.

Contraseñas con Argon2; de las sesiones solo se guarda el hash. Tras 5 intentos fallidos, espera de un minuto.
Se rechazan escrituras que vengan de otras páginas web.

| Acción | Integrante | Administrador |
|---|:-:|:-:|
| Usar la lista y el historial | ✅ | ✅ |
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
- Etapa 3: `categories` e `items`. Un producto con fecha de compra pertenece al historial; no hace falta otra tabla.

El esquema cambia solo mediante migraciones (`backend/migrations`), que se aplican al arrancar.

## Etapas

1. ✅ Base y Docker
2. ✅ Familia y acceso
3. Lista: agregar, editar, eliminar, comprar y filtrar
4. Tiempo real e historial
5. Copias de seguridad y puesta a punto
6. Extras: productos frecuentes, modo oscuro
