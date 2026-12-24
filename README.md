# FOShopping

Lista de compras compartida para la casa. Funciona solo dentro del wifi del hogar.

**Estado:** etapas 1 y 2 listas (instalación, familia, contraseñas y permisos). La lista de compras llega en la etapa 3.

## Instalar en el servidor

Hace falta Docker con Compose. Desde esta carpeta:

```bash
./scripts/preparar.sh
```

Detecta la IP del servidor, comprueba que el puerto 8090 esté libre y crea `.env`. Si está ocupado: `./scripts/preparar.sh 8091`.

```bash
docker compose up -d --build
```

Abre la dirección que mostró el primer comando desde un celular conectado al wifi. La primera persona que entra configura la familia, así que hazlo enseguida.

Reserva la IP del servidor en el router (reserva DHCP). Si cambia, corrige `LAN_IP` en `.env` y repite el segundo comando.

## Uso diario

| Para… | Comando |
|---|---|
| Ver el estado | `docker compose ps` |
| Ver errores | `docker compose logs --tail 50 app` |
| Actualizar | `docker compose up -d --build` |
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

Las decisiones técnicas están en [docs/arquitectura.md](docs/arquitectura.md).
