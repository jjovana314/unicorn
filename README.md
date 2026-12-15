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
```

## Key Endpoints

- `POST /api/v1/criteria` — Create job screening criteria
- `PUT /api/v1/applications/{criteria_id}` — Upload a CV file (`multipart/form-data`, `file` field), parse candidate info, and evaluate fit

## Scoring & Confidence

### `overall_score`

In the current evaluator, `overall_score` is an unweighted percentage (`0.0` to `100.0`) of matched criteria:

$$\text{overall\_score} = \frac{\text{matched criteria count}}{\text{total evaluated criteria count}} \times 100$$

It evaluates all items across `required_skills`, `nice_to_have`, `languages`, `education`, and `domain` with equal weight per item.

- **80–100:** Strong match — the CV explicitly mentions most of the target skills, languages, education, or domain terms.
- **50–79:** Partial / moderate match — core overlap exists, though several specific tools, frameworks, or keywords are missing (visible in `weak_points`).
- **Below 50:** Weak match — either many criteria are missing or the criteria keywords are too narrow or phrased differently from the CV text.

**Testing caveats:**
- **Equal weight for required and optional items:** `nice_to_have` items affect the score just as much as `required_skills`, so a large list of `nice_to_have` items can dilute required matches.
- **Literal substring matching:** Exact phrasing differences (for example, `Entity Framework Core` vs. `.NET` or `RAG` vs. `LLM`) can lower the score even when the broader context aligns.
- **Inspect alongside `weak_points` and `matches`:** Treat `overall_score` as a quick signal and check `weak_points` and individual `matches` for exact gaps or false negatives.

### `confidence`

In the current implementation, `confidence` is a static heuristic score determined by the criterion category (`required_skill`, `nice_to_have`, `language`, `education`, `domain`) and whether the item was matched (`found`), rather than a dynamic model probability or a factor inside `overall_score`.

- **$\ge 0.80$ (or $\ge 0.85$):** High confidence / priority signal — strong rule reliability for direct matches or clear omissions.
- **$0.50\text{–}0.79$:** Medium / borderline confidence — ambiguous or indirect matches worth reviewing manually when refining rules or synonyms.
- **$< 0.50$:** Low confidence — weak signal that should not be relied on heavily without stronger matching logic.