# FOShopping

[English version](README.en.md)

Lista de compras compartida para la casa. Funciona solo dentro del wifi del hogar.

**Estado:** etapas 1 a 4 listas (instalación, familia, lista compartida con fotos, historial y cambios instantáneos). Faltan las copias de seguridad.

## Capturas

| Entrada | Lista de compras | Agregar producto |
|:-:|:-:|:-:|
| <img src="docs/capturas/perfiles.png" alt="Pantalla de entrada: cada integrante elige su nombre" width="240"> | <img src="docs/capturas/lista.png" alt="Lista de compras por categoría, con quién pidió cada producto y su foto" width="240"> | <img src="docs/capturas/agregar.png" alt="Formulario para agregar un producto: cantidad, categoría, detalles y foto" width="240"> |
| Cada integrante elige su nombre y entra con su contraseña. | Los pendientes por categoría, con quién los pidió y su foto. | Cantidad, categoría, detalles y una foto opcional. |

## Instalar en el servidor

Hace falta Docker con Compose.

```bash
git clone https://github.com/bunnybraixen/foshopping.git && cd foshopping
```

```bash
./scripts/preparar.sh
```

Detecta la IP del servidor, comprueba que el puerto 8090 esté libre y crea `.env`. Si está ocupado: `./scripts/preparar.sh 8091`.

```bash
docker compose up -d --build
```

Abre la dirección que mostró el primer comando desde un celular conectado al wifi. La primera persona que entra configura la familia, así que hazlo enseguida.

Reserva la IP del servidor en el router (reserva DHCP). Si cambia, corrige `LAN_IP` en `.env` y repite `docker compose up -d --build`.

## Uso diario

| Para… | Comando |
|---|---|
| Ver el estado | `docker compose ps` |
| Ver errores | `docker compose logs --tail 50 app` |
| Actualizar | `git pull && docker compose up -d --build` |
| Detener sin perder datos | `docker compose down` |
| Cambiar la contraseña olvidada del administrador | `docker compose exec app python -m app.cli "Nombre"` |

⚠️ `docker compose down -v` borra todos los datos.

## Desarrollo

Base de datos de pruebas (temporal, en el puerto 5433):

```bash
docker run -d --name fos-test-db -p 127.0.0.1:5433:5432 -e POSTGRES_USER=foshopping -e POSTGRES_PASSWORD=foshopping -e POSTGRES_DB=foshopping_test --tmpfs /var/lib/postgresql/data postgres:17-alpine
```

Pruebas del backend, dentro de `backend/`:

```bash
uv run pytest
```

Pruebas y compilación de la web, dentro de `frontend/`:

```bash
npm ci && npm test && npm run build
```

Recorrido completo con dos celulares simulados, dentro de `frontend/`. Necesita la app en marcha con la base de datos **vacía**; nunca lo ejecutes contra la app de casa:

```bash
E2E_URL=http://IP:8090 npm run e2e
```

Las decisiones técnicas están en [docs/arquitectura.md](docs/arquitectura.md).
