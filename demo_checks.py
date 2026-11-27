"""Demonstrates rejection of a self-review and an invalid session assignment (also available via the web API).
Run: python demo_checks.py   (every attempt runs in a transaction that is rolled back)"""
from sqlalchemy import text
import db
from rules import RuleViolation, check_no_self_review, check_session_assignment

engine = db.get_engine()


def attempt(label, fn):
    conn = engine.connect(); tr = conn.begin()
    try:
        fn(conn); print(f"{label}: ACCEPTED (unexpected)")
    except RuleViolation as e:
        print(f"{label}: REJECTED -> {e}")
    finally:
        tr.rollback(); conn.close()


def self_review(c):  # reviewer 10 co-authored paper 7 -> review must be rejected
    c.execute(text("INSERT INTO review (paper_id,reviewer_id,overall_score,recommendation,comments_for_authors,review_submission_date)"
                   " VALUES (7,10,4,'accept','self','2026-11-01')"))
    check_no_self_review(c, 7)


def add_author_who_reviewed(c):  # changing authors of paper 1: reviewer 2 already reviewed it
    c.execute(text("INSERT INTO paper_author (paper_id,author_id,author_position,is_corresponding) VALUES (1,2,3,FALSE)"))
    check_no_self_review(c, 1)


def session_wrong_status(c):  # paper 7 is 'under review' -> cannot be scheduled
    c.execute(text("UPDATE paper SET session_id = 1 WHERE paper_id = 7")); check_session_assignment(c, 7)


def session_other_conf(c):  # paper 5 (ECML) into session 1 (ICDS)
    c.execute(text("UPDATE paper SET session_id = 1 WHERE paper_id = 5")); check_session_assignment(c, 5)


attempt("Self-review on save", self_review)
attempt("Author change creating a self-review", add_author_who_reviewed)
attempt("Session assignment of non-accepted paper", session_wrong_status)
attempt("Session assignment across conferences", session_other_conf)
