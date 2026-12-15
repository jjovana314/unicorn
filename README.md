# Unicorn

A FastAPI service for defining job screening criteria and evaluating candidates from uploaded CV files (`.pdf`, `.txt`, `.md`), featuring automatic candidate contact parsing and PostgreSQL persistence.

## Tech Stack

- Python, FastAPI, Pydantic, SQLAlchemy 2.x, `uv`
- PostgreSQL (`psycopg`), `pypdf`, `python-dotenv`

## Local Setup

1. Create a `.env` file based on `.env.example` and configure `DATABASE_URL`.
2. Install dependencies and start the development server:

```bash
uv sync
uv run fastapi dev main.py