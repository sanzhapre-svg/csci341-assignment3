"""Part 3 - FastAPI web application. Interactive admin UI: open /docs (Swagger UI).
Run: uvicorn app:app --host 0.0.0.0 --port 8000      (env DATABASE_URL = PostgreSQL URL)"""
from contextlib import asynccontextmanager
from datetime import date, datetime, time
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import inspect, text
from sqlalchemy.exc import DBAPIError, IntegrityError

import db
from rules import RuleViolation, validate_paper, validate_session_papers, check_no_self_review

engine = db.get_engine()


@asynccontextmanager
async def lifespan(_):
    if not inspect(engine).has_table("app_user"):      # first start on an empty database
        db.reset(engine)
    yield


app = FastAPI(title="Conference & Paper Review System", lifespan=lifespan)


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/docs")


def tx(fn):
    """Run fn(conn) in ONE transaction; any failure rolls everything back and is reported clearly."""
    try:
        with engine.begin() as conn:
            return fn(conn)
    except RuleViolation as e:
        raise HTTPException(422, str(e))
    except IntegrityError as e:
        raise HTTPException(409, "Database constraint violated: " + str(e.orig).strip().splitlines()[0])
    except DBAPIError as e:
        raise HTTPException(400, "Database error: " + str(e.orig).strip().splitlines()[0])


def rows(conn, sql, **p):
    return [dict(r) for r in conn.execute(text(sql), p).mappings()]


def one(conn, sql, **p):
    r = conn.execute(text(sql), p).mappings().first()
    if r is None:
        raise HTTPException(404, "Not found")
    return dict(r)


# ------------------------------------------------------------------ read-only supporting data
@app.get("/conferences", tags=["lookup"])
def conferences():
    return tx(lambda c: rows(c, "SELECT * FROM conference ORDER BY conference_id"))


@app.get("/tracks", tags=["lookup"])
def tracks():
    return tx(lambda c: rows(c, "SELECT * FROM track ORDER BY track_id"))


@app.get("/conferences/{cid}/reviewers", tags=["lookup"])
def pool(cid: int):
    return tx(lambda c: rows(c, "SELECT u.user_id, u.given_name, u.surname FROM conference_reviewer cr "
                                "JOIN app_user u ON u.user_id = cr.reviewer_id WHERE cr.conference_id = :c "
                                "ORDER BY u.user_id", c=cid))


# ------------------------------------------------------------------ users (+ author / reviewer profiles)
class AuthorIn(BaseModel):
    orcid: Optional[str] = None
    research_areas: List[str] = Field(min_length=1)


class ReviewerIn(BaseModel):
    years_experience: int
    expertise_areas: List[str] = Field(min_length=1)


class UserIn(BaseModel):
    given_name: str
    surname: str
    email: str
    affiliation: str
    country: str
    phone_number: str
    author: Optional[AuthorIn] = None
    reviewer: Optional[ReviewerIn] = None


def save_profiles(c, uid, u: UserIn):
    if not (u.author or u.reviewer):
        raise RuleViolation("Every user must be an author, a reviewer, or both.")
    if u.author:
        c.execute(text("INSERT INTO author (author_id, orcid) VALUES (:i, :o) "
                       "ON CONFLICT (author_id) DO UPDATE SET orcid = EXCLUDED.orcid"),
                  {"i": uid, "o": u.author.orcid})
        c.execute(text("DELETE FROM author_research_area WHERE author_id = :i"), {"i": uid})
        c.execute(text("INSERT INTO author_research_area (author_id, area_label) VALUES (:i, :a)"),
                  [{"i": uid, "a": a} for a in dict.fromkeys(u.author.research_areas)])
    else:
        c.execute(text("DELETE FROM author WHERE author_id = :i"), {"i": uid})   # blocked if it has papers
    if u.reviewer:
        c.execute(text("INSERT INTO reviewer (reviewer_id, years_experience) VALUES (:i, :y) "
                       "ON CONFLICT (reviewer_id) DO UPDATE SET years_experience = EXCLUDED.years_experience"),
                  {"i": uid, "y": u.reviewer.years_experience})
        c.execute(text("DELETE FROM reviewer_expertise WHERE reviewer_id = :i"), {"i": uid})
        c.execute(text("INSERT INTO reviewer_expertise (reviewer_id, area_label) VALUES (:i, :a)"),
                  [{"i": uid, "a": a} for a in dict.fromkeys(u.reviewer.expertise_areas)])
    else:
        c.execute(text("DELETE FROM reviewer WHERE reviewer_id = :i"), {"i": uid})


def user_dict(c, uid):
    u = one(c, "SELECT * FROM app_user WHERE user_id = :i", i=uid)
    a = c.execute(text("SELECT orcid FROM author WHERE author_id = :i"), {"i": uid}).first()
    u["author"] = None if a is None else {"orcid": a.orcid, "research_areas": [r["area_label"] for r in rows(
        c, "SELECT area_label FROM author_research_area WHERE author_id = :i ORDER BY 1", i=uid)]}
    r = c.execute(text("SELECT years_experience FROM reviewer WHERE reviewer_id = :i"), {"i": uid}).first()
    u["reviewer"] = None if r is None else {"years_experience": r.years_experience, "expertise_areas": [
        x["area_label"] for x in rows(c, "SELECT area_label FROM reviewer_expertise WHERE reviewer_id = :i ORDER BY 1", i=uid)]}
    return u


@app.get("/users", tags=["users"])
def list_users():
    return tx(lambda c: rows(c, "SELECT u.*, EXISTS(SELECT 1 FROM author a WHERE a.author_id=u.user_id) AS is_author, "
                                "EXISTS(SELECT 1 FROM reviewer r WHERE r.reviewer_id=u.user_id) AS is_reviewer "
                                "FROM app_user u ORDER BY user_id"))


@app.get("/users/{uid}", tags=["users"])
def get_user(uid: int):
    return tx(lambda c: user_dict(c, uid))


@app.post("/users", status_code=201, tags=["users"])
def create_user(u: UserIn):
    def f(c):
        uid = c.execute(text("INSERT INTO app_user (given_name, surname, email, affiliation, country, phone_number) "
                             "VALUES (:given_name, :surname, :email, :affiliation, :country, :phone_number) "
                             "RETURNING user_id"), u.model_dump(include={"given_name", "surname", "email", "affiliation",
                                                                        "country", "phone_number"})).scalar()
        save_profiles(c, uid, u)
        return user_dict(c, uid)
    return tx(f)


@app.put("/users/{uid}", tags=["users"])
def update_user(uid: int, u: UserIn):
    def f(c):
        one(c, "SELECT 1 FROM app_user WHERE user_id = :i", i=uid)
        c.execute(text("UPDATE app_user SET given_name=:given_name, surname=:surname, email=:email, "
                       "affiliation=:affiliation, country=:country, phone_number=:phone_number WHERE user_id=:i"),
                  {**u.model_dump(include={"given_name", "surname", "email", "affiliation", "country", "phone_number"}), "i": uid})
        save_profiles(c, uid, u)
        return user_dict(c, uid)
    return tx(f)


@app.delete("/users/{uid}", tags=["users"])
def delete_user(uid: int):
    def f(c):   # profiles cascade; users with papers/reviews/coordinator/chair roles are refused (RESTRICT)
        one(c, "DELETE FROM app_user WHERE user_id = :i RETURNING user_id", i=uid)
        return {"deleted_user_id": uid}
    return tx(f)


# ------------------------------------------------------------------ papers (+ authorship, keywords, versions)
class AuthorshipIn(BaseModel):
    author_id: int
    author_position: int
    is_corresponding: bool = False


class VersionIn(BaseModel):
    version_no: int
    file_location: str
    uploaded_at: Optional[datetime] = None
    change_note: Optional[str] = None


class PaperIn(BaseModel):
    track_id: int
    title: str
    abstract: str
    submission_date: date
    status: str = "submitted"
    session_id: Optional[int] = None
    keywords: List[str] = Field(min_length=1)
    authors: List[AuthorshipIn] = Field(min_length=1)
    versions: List[VersionIn] = Field(min_length=1)


def save_paper_children(c, pid, p: PaperIn):
    if sum(a.is_corresponding for a in p.authors) != 1:
        raise RuleViolation("Exactly one author must be the corresponding author.")
    c.execute(text("DELETE FROM paper_keyword WHERE paper_id = :p"), {"p": pid})
    c.execute(text("INSERT INTO paper_keyword (paper_id, keyword) VALUES (:p, :k)"),
              [{"p": pid, "k": k} for k in dict.fromkeys(p.keywords)])
    c.execute(text("DELETE FROM paper_author WHERE paper_id = :p"), {"p": pid})
    c.execute(text("INSERT INTO paper_author (paper_id, author_id, author_position, is_corresponding) "
                   "VALUES (:p, :a, :pos, :c)"),
              [{"p": pid, "a": a.author_id, "pos": a.author_position, "c": a.is_corresponding} for a in p.authors])
    c.execute(text("DELETE FROM paper_version WHERE paper_id = :p"), {"p": pid})
    c.execute(text("INSERT INTO paper_version (paper_id, version_no, file_location, uploaded_at, change_note) "
                   "VALUES (:p, :n, :f, COALESCE(CAST(:u AS TIMESTAMP), CURRENT_TIMESTAMP), :note)"),
              [{"p": pid, "n": v.version_no, "f": v.file_location, "u": v.uploaded_at, "note": v.change_note}
               for v in p.versions])
    validate_paper(c, pid)       # self-review check (authors changed) + session-assignment check


def paper_dict(c, pid):
    p = one(c, "SELECT * FROM paper WHERE paper_id = :p", p=pid)
    p["keywords"] = [r["keyword"] for r in rows(c, "SELECT keyword FROM paper_keyword WHERE paper_id=:p ORDER BY 1", p=pid)]
    p["authors"] = rows(c, "SELECT author_id, author_position, is_corresponding FROM paper_author "
                           "WHERE paper_id=:p ORDER BY author_position", p=pid)
    p["versions"] = rows(c, "SELECT version_no, file_location, uploaded_at, change_note FROM paper_version "
                            "WHERE paper_id=:p ORDER BY version_no DESC", p=pid)
    return p


@app.get("/papers", tags=["papers"])
def list_papers():
    return tx(lambda c: rows(c, "SELECT paper_id, track_id, title, status, session_id FROM paper ORDER BY paper_id"))


@app.get("/papers/{pid}", tags=["papers"])
def get_paper(pid: int):
    return tx(lambda c: paper_dict(c, pid))


@app.post("/papers", status_code=201, tags=["papers"])
def create_paper(p: PaperIn):
    def f(c):
        pid = c.execute(text("INSERT INTO paper (track_id, title, abstract, submission_date, status, session_id) "
                             "VALUES (:track_id, :title, :abstract, :submission_date, :status, :session_id) "
                             "RETURNING paper_id"),
                        p.model_dump(include={"track_id", "title", "abstract", "submission_date", "status",
                                              "session_id"})).scalar()
        save_paper_children(c, pid, p)
        return paper_dict(c, pid)
    return tx(f)


@app.put("/papers/{pid}", tags=["papers"])
def update_paper(pid: int, p: PaperIn):
    def f(c):
        one(c, "SELECT 1 FROM paper WHERE paper_id = :p", p=pid)
        c.execute(text("UPDATE paper SET track_id=:track_id, title=:title, abstract=:abstract, "
                       "submission_date=:submission_date, status=:status, session_id=:session_id WHERE paper_id=:p"),
                  {**p.model_dump(include={"track_id", "title", "abstract", "submission_date", "status", "session_id"}),
                   "p": pid})
        save_paper_children(c, pid, p)
        return paper_dict(c, pid)
    return tx(f)


@app.delete("/papers/{pid}", tags=["papers"])
def delete_paper(pid: int):
    def f(c):   # versions, authorships, keywords and reviews are removed by ON DELETE CASCADE
        one(c, "DELETE FROM paper WHERE paper_id = :p RETURNING paper_id", p=pid)
        return {"deleted_paper_id": pid}
    return tx(f)


# ------------------------------------------------------------------ reviews
class ReviewIn(BaseModel):
    paper_id: int
    reviewer_id: int
    overall_score: int
    recommendation: str
    comments_for_authors: str
    confidential_comments: Optional[str] = None
    review_submission_date: date = Field(default_factory=date.today)


@app.get("/reviews", tags=["reviews"])
def list_reviews():
    return tx(lambda c: rows(c, "SELECT * FROM review ORDER BY review_id"))


@app.get("/reviews/{rid}", tags=["reviews"])
def get_review(rid: int):
    return tx(lambda c: one(c, "SELECT * FROM review WHERE review_id = :r", r=rid))


@app.post("/reviews", status_code=201, tags=["reviews"])
def create_review(r: ReviewIn):
    def f(c):
        rid = c.execute(text("INSERT INTO review (paper_id, reviewer_id, overall_score, recommendation, "
                             "comments_for_authors, confidential_comments, review_submission_date) VALUES "
                             "(:paper_id, :reviewer_id, :overall_score, :recommendation, :comments_for_authors, "
                             ":confidential_comments, :review_submission_date) RETURNING review_id"),
                        r.model_dump()).scalar()
        check_no_self_review(c, r.paper_id)          # check 1: rolls back the INSERT if violated
        return one(c, "SELECT * FROM review WHERE review_id = :r", r=rid)
    return tx(f)


@app.put("/reviews/{rid}", tags=["reviews"])
def update_review(rid: int, r: ReviewIn):
    def f(c):
        one(c, "SELECT 1 FROM review WHERE review_id = :r", r=rid)
        c.execute(text("UPDATE review SET paper_id=:paper_id, reviewer_id=:reviewer_id, overall_score=:overall_score, "
                       "recommendation=:recommendation, comments_for_authors=:comments_for_authors, "
                       "confidential_comments=:confidential_comments, review_submission_date=:review_submission_date "
                       "WHERE review_id=:rid"), {**r.model_dump(), "rid": rid})
        check_no_self_review(c, r.paper_id)
        return one(c, "SELECT * FROM review WHERE review_id = :r", r=rid)
    return tx(f)


@app.delete("/reviews/{rid}", tags=["reviews"])
def delete_review(rid: int):
    def f(c):
        one(c, "DELETE FROM review WHERE review_id = :r RETURNING review_id", r=rid)
        return {"deleted_review_id": rid}
    return tx(f)


# ------------------------------------------------------------------ sessions
class SessionIn(BaseModel):
    conference_id: int
    title: str
    session_date: date
    start_time: time
    end_time: time
    room_label: str
    chair_id: int


def session_dict(c, sid):
    s = one(c, "SELECT * FROM conference_session WHERE session_id = :s", s=sid)
    s["papers"] = rows(c, "SELECT paper_id, title FROM paper WHERE session_id = :s ORDER BY paper_id", s=sid)
    return s


@app.get("/sessions", tags=["sessions"])
def list_sessions():
    return tx(lambda c: rows(c, "SELECT * FROM conference_session ORDER BY session_id"))


@app.get("/sessions/{sid}", tags=["sessions"])
def get_session(sid: int):
    return tx(lambda c: session_dict(c, sid))


@app.post("/sessions", status_code=201, tags=["sessions"])
def create_session(s: SessionIn):
    def f(c):
        sid = c.execute(text("INSERT INTO conference_session (conference_id, title, session_date, start_time, end_time, "
                             "room_label, chair_id) VALUES (:conference_id, :title, :session_date, :start_time, "
                             ":end_time, :room_label, :chair_id) RETURNING session_id"), s.model_dump()).scalar()
        return session_dict(c, sid)
    return tx(f)


@app.put("/sessions/{sid}", tags=["sessions"])
def update_session(sid: int, s: SessionIn):
    def f(c):
        one(c, "SELECT 1 FROM conference_session WHERE session_id = :s", s=sid)
        c.execute(text("UPDATE conference_session SET conference_id=:conference_id, title=:title, "
                       "session_date=:session_date, start_time=:start_time, end_time=:end_time, "
                       "room_label=:room_label, chair_id=:chair_id WHERE session_id=:sid"), {**s.model_dump(), "sid": sid})
        validate_session_papers(c, sid)       # check 2 after a change of the session's conference
        return session_dict(c, sid)
    return tx(f)


@app.delete("/sessions/{sid}", tags=["sessions"])
def delete_session(sid: int):
    def f(c):   # assigned papers are un-scheduled (paper.session_id ON DELETE SET NULL)
        one(c, "DELETE FROM conference_session WHERE session_id = :s RETURNING session_id", s=sid)
        return {"deleted_session_id": sid}
    return tx(f)
