# FOShopping

[Versión en español](README.md)

A shared shopping list for the household. It only works on the home wifi.

**Status:** stages 1 to 4 done (installation, family, shared list with photos, history and instant updates). Backups are still to come.

## Screenshots

| Sign-in | Shopping list | Add item |
|:-:|:-:|:-:|
| <img src="docs/capturas/perfiles.png" alt="Sign-in screen: each family member picks their name" width="240"> | <img src="docs/capturas/lista.png" alt="Shopping list by category, with who asked for each item and its photo" width="240"> | <img src="docs/capturas/agregar.png" alt="Form to add an item: quantity, category, details and photo" width="240"> |
| Each family member picks their name and signs in with their password. | Pending items by category, with who asked for them and their photo. | Quantity, category, details and an optional photo. |

## Installing on the server

You need Docker with Compose.

```bash
git clone https://github.com/bunnybraixen/foshopping.git && cd foshopping
```

```bash
./scripts/preparar.sh
```

It detects the server's IP, checks that port 8090 is free and creates `.env`. If the port is taken: `./scripts/preparar.sh 8091`.

```bash
docker compose up -d --build
```

Open the address the first command printed from a phone on the wifi. The first person to open it sets up the family, so do it right away.

Reserve the server's IP in the router (DHCP reservation). If it changes, fix `LAN_IP` in `.env` and run `docker compose up -d --build` again.

## Day-to-day use

| To… | Command |
|---|---|
| Check the status | `docker compose ps` |
| See errors | `docker compose logs --tail 50 app` |
| Update | `git pull && docker compose up -d --build` |
| Stop without losing data | `docker compose down` |
| Reset the administrator's forgotten password | `docker compose exec app python -m app.cli "Name"` |

⚠️ `docker compose down -v` deletes all data.

## Development

Test database (temporary, on port 5433):

```bash
docker run -d --name fos-test-db -p 127.0.0.1:5433:5432 -e POSTGRES_USER=foshopping -e POSTGRES_PASSWORD=foshopping -e POSTGRES_DB=foshopping_test --tmpfs /var/lib/postgresql/data postgres:17-alpine
```

Backend tests, inside `backend/`:

```bash
uv run pytest
```

Web tests and build, inside `frontend/`:

```bash
npm ci && npm test && npm run build
```

Full end-to-end run with two simulated phones, inside `frontend/`. It needs the app running with an **empty** database; never run it against the home app:

```bash
E2E_URL=http://IP:8090 npm run e2e
```

The technical decisions are in [docs/arquitectura.md](docs/arquitectura.md) (in Spanish).
