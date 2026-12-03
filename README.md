## Run locally with Docker Compose

From the repository root, start the API and PostgreSQL, then apply the database migrations:

```bash
docker compose up -d --build
docker compose exec api python -m alembic upgrade head
```

Verify that the API is running and can read from PostgreSQL:

```bash
curl -i http://127.0.0.1:8001/health
curl -i http://127.0.0.1:8001/products
```

Both endpoints should return `200 OK`. On a fresh database, `/products` returns `[]`.

Stop the services with `docker compose down`. The named volume preserves PostgreSQL data between runs. The credentials in `compose.yaml` are for local development.