"""Part 2 - every SQL operation executed through Python + SQLAlchemy (parameterised text()).
Run:  python part2_queries.py      (env DATABASE_URL selects the PostgreSQL database)
Each mutation / demo runs in its own transaction on the original seed data and is rolled back."""
from contextlib import contextmanager
from sqlalchemy import text
import db


@contextmanager
def sandbox(engine):
    conn = engine.connect()
    trans = conn.begin()
    try:
        yield conn
    finally:
        trans.rollback()          # restores the seed data
        conn.close()


def table(cols, rows):
    rows = [["NULL" if v is None else str(v) for v in r] for r in rows]
    w = [max(len(str(c)), *(len(r[i]) for r in rows)) if rows else len(str(c)) for i, c in enumerate(cols)]
    print(" | ".join(str(c).ljust(w[i]) for i, c in enumerate(cols)))
    print("-+-".join("-" * x for x in w))
    for r in rows:
        print(" | ".join(r[i].ljust(w[i]) for i in range(len(cols))))
    print(f"({len(rows)} rows)")


def run(conn, label, sql, params=None):
    print(f"\n[{label}]\n{sql.strip()}")
    if params:
        print("params:", params)
    res = conn.execute(text(sql), params or {})
    if res.returns_rows:
        table(list(res.keys()), res.fetchall())
    else:
        print("rows affected:", res.rowcount)


# ---------------------------------------------------------------- SQL statements
Q31_SELECT = "SELECT user_id, given_name, surname, email, phone_number FROM app_user WHERE email = :email"
Q31 = "UPDATE app_user SET phone_number = :phone WHERE email = :email"

Q32_SELECT = "SELECT conference_id, acronym, city, review_deadline FROM conference ORDER BY conference_id"
Q32 = """UPDATE conference
SET review_deadline = review_deadline + CASE WHEN city = :home_city
                                             THEN CAST(:home_days AS INTEGER)
                                             ELSE CAST(:other_days AS INTEGER) END"""

Q41_SELECT = """SELECT p.paper_id, p.title, p.status,
  (SELECT COUNT(*) FROM paper_author x WHERE x.paper_id = p.paper_id) AS authorships,
  (SELECT COUNT(*) FROM paper_keyword x WHERE x.paper_id = p.paper_id) AS keywords,
  (SELECT COUNT(*) FROM paper_version x WHERE x.paper_id = p.paper_id) AS versions,
  (SELECT COUNT(*) FROM review x WHERE x.paper_id = p.paper_id) AS reviews
FROM paper p ORDER BY p.paper_id"""
Q41 = """DELETE FROM paper
WHERE status = 'withdrawn'
  AND paper_id IN (SELECT pa.paper_id FROM paper_author pa
                   JOIN app_user u ON u.user_id = pa.author_id
                   WHERE pa.is_corresponding AND u.email = :email)"""
# paper_author, paper_keyword, paper_version and review rows disappear through ON DELETE CASCADE

Q42_SELECT = """SELECT s.session_id, s.conference_id, c.city, s.title,
  (SELECT COUNT(*) FROM paper p WHERE p.session_id = s.session_id) AS papers
FROM conference_session s JOIN conference c ON c.conference_id = s.conference_id ORDER BY s.session_id"""
Q42 = """DELETE FROM conference_session s
WHERE s.conference_id IN (SELECT conference_id FROM conference WHERE city = :city)
  AND NOT EXISTS (SELECT 1 FROM paper p WHERE p.session_id = s.session_id)"""

Q51 = """SELECT p.paper_id, p.title, u.given_name || ' ' || u.surname AS corresponding_author, u.email,
       t.name AS track_name, c.conference_id, c.acronym
FROM paper p
JOIN paper_author pa ON pa.paper_id = p.paper_id AND pa.is_corresponding
JOIN app_user u ON u.user_id = pa.author_id
JOIN track t ON t.track_id = p.track_id
JOIN conference c ON c.conference_id = t.conference_id
WHERE p.status = 'accepted'
ORDER BY p.paper_id"""

Q52 = "SELECT paper_id, title FROM paper WHERE abstract ILIKE :pattern ORDER BY paper_id"

Q53 = """SELECT version_no, file_location, uploaded_at FROM paper_version
WHERE paper_id = :paper_id ORDER BY version_no DESC"""

Q54 = """SELECT DISTINCT u.user_id, u.given_name || ' ' || u.surname AS full_name, u.email
FROM conference_reviewer cr
JOIN reviewer r ON r.reviewer_id = cr.reviewer_id
JOIN reviewer_expertise e ON e.reviewer_id = r.reviewer_id
JOIN app_user u ON u.user_id = r.reviewer_id
WHERE cr.conference_id = :conference_id AND e.area_label = :area AND r.years_experience >= :min_years
ORDER BY u.user_id"""

Q61 = """SELECT t.track_id, t.name, t.conference_id,
       COUNT(DISTINCT p.paper_id) AS paper_count, COUNT(DISTINCT pa.author_id) AS author_count
FROM track t
LEFT JOIN paper p ON p.track_id = t.track_id
LEFT JOIN paper_author pa ON pa.paper_id = p.paper_id
GROUP BY t.track_id, t.name, t.conference_id
ORDER BY t.track_id"""

Q62 = """SELECT r.reviewer_id, u.given_name || ' ' || u.surname AS full_name,
       COUNT(rv.review_id) AS review_count, ROUND(AVG(rv.overall_score), 2) AS avg_score
FROM reviewer r
JOIN app_user u ON u.user_id = r.reviewer_id
LEFT JOIN review rv ON rv.reviewer_id = r.reviewer_id
GROUP BY r.reviewer_id, u.given_name, u.surname
ORDER BY r.reviewer_id"""

Q63 = """SELECT c.conference_id, c.acronym,
       COUNT(DISTINCT p.paper_id) AS total_papers,
       COUNT(DISTINCT p.paper_id) FILTER (WHERE p.status = 'accepted') AS accepted_papers,
       ROUND(AVG(rv.overall_score), 2) AS avg_review_score
FROM conference c
LEFT JOIN track t ON t.conference_id = c.conference_id
LEFT JOIN paper p ON p.track_id = t.track_id
LEFT JOIN review rv ON rv.paper_id = p.paper_id      -- reviews are the only multiplying join; papers use DISTINCT
GROUP BY c.conference_id, c.acronym
ORDER BY c.conference_id"""

Q64 = """WITH counts AS (
  SELECT r.reviewer_id, COUNT(rv.review_id) AS review_count
  FROM reviewer r LEFT JOIN review rv ON rv.reviewer_id = r.reviewer_id
  GROUP BY r.reviewer_id),
overall AS (SELECT AVG(review_count) AS avg_count FROM counts)
SELECT c.reviewer_id, u.given_name || ' ' || u.surname AS full_name, c.review_count,
       ROUND(o.avg_count, 2) AS overall_avg
FROM counts c CROSS JOIN overall o JOIN app_user u ON u.user_id = c.reviewer_id
WHERE c.review_count > o.avg_count
ORDER BY c.reviewer_id"""

Q7 = """SELECT c.conference_id, c.acronym,
       COUNT(*) FILTER (WHERE p.status = 'accepted') AS accepted,
       COUNT(*) FILTER (WHERE p.status = 'rejected') AS rejected,
       ROUND(100.0 * COUNT(*) FILTER (WHERE p.status = 'accepted')
             / NULLIF(COUNT(*) FILTER (WHERE p.status IN ('accepted','rejected')), 0), 2) AS acceptance_rate
FROM conference c
LEFT JOIN track t ON t.conference_id = c.conference_id
LEFT JOIN paper p ON p.track_id = t.track_id
GROUP BY c.conference_id, c.acronym
ORDER BY c.conference_id"""

Q8 = """SELECT * FROM accepted_paper_schedule
ORDER BY conference_id, session_date, start_time, session_id, paper_id"""


def main():
    engine = db.get_engine()
    print("=== Task 1: CREATE statements (schema.sql + view.sql executed) ===")
    db.create_schema(engine)
    print("Tables and constraints created.")
    print("\n=== Task 2: INSERT statements (seed.sql executed) ===")
    db.seed(engine)
    table(["table", "row_count"], list(db.row_counts(engine).items()))

    print("\n=== Task 3.1 ===")
    P = {"email": "arman.armanov@example.com", "phone": "+77773414141"}
    with sandbox(engine) as c:
        run(c, "3.1 before", Q31_SELECT, {"email": P["email"]})
        run(c, "3.1 UPDATE", Q31, P)
        run(c, "3.1 after", Q31_SELECT, {"email": P["email"]})
    print("\n=== Task 3.2 ===")
    with sandbox(engine) as c:
        run(c, "3.2 before", Q32_SELECT)
        run(c, "3.2 UPDATE", Q32, {"home_city": "Astana", "home_days": 7, "other_days": 3})
        run(c, "3.2 after", Q32_SELECT)

    print("\n=== Task 4.1 ===")
    with sandbox(engine) as c:
        run(c, "4.1 before", Q41_SELECT)
        run(c, "4.1 DELETE", Q41, {"email": "amina.aminova@example.com"})
        run(c, "4.1 after", Q41_SELECT)
        table(["table", "rows"], [(t, c.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar())
                                  for t in ("app_user", "track", "conference", "paper", "paper_author",
                                            "paper_keyword", "paper_version", "review")])
    print("\n=== Task 4.2 ===")
    with sandbox(engine) as c:
        run(c, "4.2 before", Q42_SELECT)
        run(c, "4.2 DELETE", Q42, {"city": "Astana"})
        run(c, "4.2 after", Q42_SELECT)

    print("\n=== Task 5-8 (read-only) ===")
    with engine.connect() as c:
        run(c, "5.1", Q51)
        run(c, "5.2", Q52, {"pattern": "%machine learning%"})
        run(c, "5.3", Q53, {"paper_id": 1})
        run(c, "5.4", Q54, {"conference_id": 1, "area": "Databases", "min_years": 3})
        run(c, "6.1", Q61)
        run(c, "6.2", Q62)
        run(c, "6.3", Q63)
        run(c, "6.4", Q64)
        run(c, "7", Q7)
    with sandbox(engine) as c:                  # view (re)created inside a rolled-back transaction
        print("\n[8 CREATE VIEW]\n" + (db.BASE / "view.sql").read_text())
        c.execute(text((db.BASE / "view.sql").read_text()))
        run(c, "8 query the view", Q8)
    print("\nSeed data intact: all mutations were rolled back. To restore explicitly: python db.py")


if __name__ == "__main__":
    main()
