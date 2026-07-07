# Alembic migrations

The application metadata schema is managed with Alembic. Initial migration
lives in `versions/0001_initial.py`; subsequent revisions should follow
the autogenerate pattern:

```bash
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

The `env.py` reads `DATABASE_URL` from the same `app.core.config.settings`
the runtime uses, so the URL never drifts between migrations and the app.