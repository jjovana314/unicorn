# Unicorn

FastAPI servis za kreiranje kriterijuma za zapošljavanje i ocenjivanje kandidata na osnovu uploadovanog CV fajla (`.pdf`, `.txt`, `.md`), uz automatsko parsiranje podataka kandidata i čuvanje rezultata u PostgreSQL bazi.

## Stack

- Python, FastAPI, Pydantic, SQLAlchemy 2.x, `uv`
- PostgreSQL (`psycopg`), `pypdf`, `python-dotenv`

## Pokretanje lokalno

1. Kreiraj `.env` na osnovu `.env.example` i podesi `DATABASE_URL`.
2. Instaliraj zavisnosti i pokreni server:

```bash
uv sync
uv run fastapi dev main.py