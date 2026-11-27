# CSCI 341 – Assignment 3: Research Conference & Paper Review Management System

## 1. Software versions
Python 3.14 · PostgreSQL 17 (local; `dump.sql` from 17.12) · SQLAlchemy 2.0.57 · psycopg2-binary 2.9.13 · FastAPI 0.162.0 ·
Pydantic 2.14.3 · Uvicorn (see `requirements.txt`). Deployed on Render (web service + managed PostgreSQL).

## 2. Files
| File | Purpose |
|---|---|
| `schema.sql`, `view.sql` | Tables, constraints, indexes, view `accepted_paper_schedule` (schema.sql is repeatable: drops then recreates) |
| `seed.sql` | Sample data (12 users, 3 conferences, 13 papers, 16 versions, 15 reviews …) |
| `db.py` | Engine, `create_schema`, `seed`, `reset`, `row_counts`; `python db.py` restores the original dataset |
| `part2_queries.py` | Part 2: tasks 1–8, SQL + results printed with task labels |
| `rules.py` | The two required application checks |
| `demo_checks.py` | Demonstrates rejected self-review and rejected session assignments |
| `app.py` | Part 3: FastAPI web application (admin UI = Swagger at `/docs`) |
| `dump.sql` | pg_dump export (create it with the command in §3) |

## 3. Database creation / restoration
```bash
createdb conference_db
export DATABASE_URL="postgresql+psycopg2://USER:PASSWORD@localhost:5432/conference_db"
pip install -r requirements.txt
python db.py                      # creates schema + view and loads seed data (also RESTORES the initial dataset)
pg_dump --no-owner conference_db > dump.sql     # plain SQL export for submission
# alternative restore from the dump:  psql conference_db < dump.sql
```
## 4. Running
* Part 2: `python part2_queries.py` – recreates + seeds the DB (tasks 1–2), then runs tasks 3–8. Every
  update/delete demo runs in its own transaction on the original seed data and is **rolled back**; queries are read-only.
* Checks demo: `python demo_checks.py`.
* Web app: `uvicorn app:app --host 0.0.0.0 --port 8000` → open `http://localhost:8000/docs`.
  On an empty database the app creates the schema and seed data at start-up.
* Deployment (e.g. Render/Railway): create a PostgreSQL instance, set `DATABASE_URL`, start command
  `uvicorn app:app --host 0.0.0.0 --port $PORT`.

## 5. Schema, keys and references (follows Appendix A; integer surrogate IDs instead of the String IDs of my Assignment 1 UML)
| Table | PK | Foreign keys (ON DELETE) |
|---|---|---|
| app_user | user_id | – ; `email` UNIQUE |
| author / reviewer | author_id / reviewer_id | → app_user (CASCADE); reviewer `years_experience >= 0` |
| author_research_area, reviewer_expertise | (id, area_label) | → author / reviewer (CASCADE) |
| conference | conference_id | – ; CHECK `end_date >= start_date` |
| conference_host | (conference_id, host_name) | → conference (CASCADE) |
| conference_reviewer | (conference_id, reviewer_id) | → conference (CASCADE), reviewer (CASCADE) |
| track | track_id | conference_id → conference (CASCADE); coordinator_id → reviewer (RESTRICT); UNIQUE (conference_id, name) |
| conference_session | session_id | conference_id → conference (CASCADE); chair_id → reviewer (RESTRICT); CHECK `end_time > start_time` |
| paper | paper_id | track_id → track (RESTRICT); session_id → conference_session (SET NULL, nullable); CHECK status ∈ {submitted, under review, accepted, rejected, withdrawn} |
| paper_keyword | (paper_id, keyword) | → paper (CASCADE) |
| paper_author | (paper_id, author_id) | paper_id → paper (CASCADE); author_id → author (RESTRICT); UNIQUE (paper_id, author_position); CHECK position > 0; partial UNIQUE index: ≤ 1 corresponding author per paper |
| paper_version | (paper_id, version_no) | paper_id → paper (**CASCADE**); CHECK version_no > 0; gaps allowed, highest number = current |
| review | review_id | paper_id → paper (CASCADE); reviewer_id → reviewer (RESTRICT); UNIQUE (paper_id, reviewer_id); CHECK score 1–5, recommendation ∈ {accept, reject}; all mandatory columns NOT NULL (only completed reviews stored) |

Deleting a conference removes its tracks, sessions, hosts and pool rows but never users/reviewers; it is refused while
papers still belong to its tracks (RESTRICT). Foreign keys are never disabled.

## 6. Required application checks (`rules.py`)
1. **No self-review** – checked when a review is created/updated (`POST/PUT /reviews`) and when a paper's authors change
   (`POST/PUT /papers`).
2. **Session assignment** – a scheduled paper must be `accepted` and its track's conference must equal the session's
   conference. Checked on paper create/update (status, track, session) and on session update (conference change).
   Violations are **rejected** (HTTP 422); every operation runs in one transaction, so the whole change is rolled back.

## 7. Optional business rules
| Rule | Status |
|---|---|
| Every user is an author, a reviewer or both | Enforced by the application (user create/update) and true in the seed data |
| ≥ 1 author, ≥ 1 keyword, ≥ 1 version per paper | Enforced by the application (paper create/update); true in seed |
| Exactly one corresponding author per paper | At most one: DB partial unique index; exactly one: application; true in seed |
| Author/research and reviewer/expertise labels ≥ 1 | Enforced by the application; true in seed |
| Track coordinator / session chair belong to the conference's reviewer pool | **Not enforced** (documented); true in seed |
| Conference has ≥ 1 host, ≥ 1 track, ≥ 1 pool reviewer | **Not enforced** (conferences are read-only in the web app); true in seed |
| Author positions form 1..N | **Not enforced** (only unique and positive); true in seed |

## 8. Design assumptions
* Conference city comparison for task 3.2 / 4.2 is exact (`'Astana'`).
* Task 6.3 average is over all reviews of the conference's papers (each review once), including withdrawn papers' reviews.
* Task 7 counts only accepted + rejected papers in the denominator.
* The view does not filter on status because the application guarantees that only accepted papers have a session.
* Changes versus Assignment 1: none material; String IDs became auto-generated integers; `PAPER.session_id` models the
  "Presents" relationship; `is_corresponding` partial unique index added.

## 9. Query parameter values used in Part 2
3.1 email `arman.armanov@example.com`, phone `+77773414141` · 3.2 city `Astana`, +7 days, otherwise +3 ·
4.1 email `amina.aminova@example.com` (removes papers 11 and 12 and their dependents; paper 13, whose corresponding
author is Dana Serikova, is kept) · 4.2 city `Astana` (removes empty session 3; empty session 5 in Berlin is kept) ·
5.2 pattern `%machine learning%` (ILIKE) · 5.3 paper_id `1` (versions 3, 2, 1) · 5.4 conference `1`, area `Databases`,
min 3 years → reviewers 2, 6, 7, 10 (reviewer 5 has 2 years) · 6.4 overall average review count 15/7 ≈ 2.14 → reviewers 5, 6, 7.
Expected 7: ICDS 2026 = 80.00 (4 acc / 1 rej), ECML 2027 = 66.67 (2/1), SDE 2027 = NULL.

## 10. Demonstrating the web app (Swagger `/docs`, or curl)
* **Valid CRUD**: `POST /users`, `PUT /users/{id}`, `POST /papers` (with authors/keywords/versions), `PUT/DELETE /papers/{id}`,
  `POST/PUT/DELETE /reviews`, `POST/PUT/DELETE /sessions`.
* **Self-review rejected**: `POST /reviews` with `{"paper_id":7,"reviewer_id":10,"overall_score":4,"recommendation":"accept","comments_for_authors":"x"}` → 422.
* **Invalid session assignment rejected**: `PUT /papers/7` with `"session_id": 1` (status “under review”) → 422; or
  `PUT /papers/5` with `"session_id": 1` (different conference) → 422.
