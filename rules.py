"""The two required application checks (Part 1). All functions read the CURRENT state inside the
caller's transaction, so callers write first, validate, and let the transaction roll back on error."""
from sqlalchemy import text


class RuleViolation(Exception):
    pass


def check_no_self_review(conn, paper_id):
    """Check 1a: no review on `paper_id` may be written by one of the paper's authors.
    Called after saving a review, and (check 1b) after changing a paper's authors."""
    rows = conn.execute(text(
        "SELECT r.review_id, r.reviewer_id FROM review r "
        "JOIN paper_author pa ON pa.paper_id = r.paper_id AND pa.author_id = r.reviewer_id "
        "WHERE r.paper_id = :p"), {"p": paper_id}).fetchall()
    if rows:
        raise RuleViolation(
            f"Self-review rejected: reviewer {rows[0].reviewer_id} is an author of paper {paper_id}.")


def check_session_assignment(conn, paper_id):
    """Check 2: a scheduled paper must be accepted, and its track and session must belong to the
    same conference. Called after any change to paper status/track/session or session conference."""
    row = conn.execute(text(
        "SELECT p.status, t.conference_id AS track_conf, s.conference_id AS session_conf, s.session_id "
        "FROM paper p JOIN track t ON t.track_id = p.track_id "
        "JOIN conference_session s ON s.session_id = p.session_id "
        "WHERE p.paper_id = :p"), {"p": paper_id}).first()
    if row is None:                       # not assigned to a session -> nothing to check
        return
    if row.status != "accepted":
        raise RuleViolation(
            f"Invalid session assignment: paper {paper_id} has status '{row.status}', not 'accepted'.")
    if row.track_conf != row.session_conf:
        raise RuleViolation(
            f"Invalid session assignment: paper {paper_id} belongs to conference {row.track_conf} "
            f"but session {row.session_id} belongs to conference {row.session_conf}.")


def validate_paper(conn, paper_id):
    check_no_self_review(conn, paper_id)
    check_session_assignment(conn, paper_id)


def validate_session_papers(conn, session_id):
    for (pid,) in conn.execute(text("SELECT paper_id FROM paper WHERE session_id = :s"),
                               {"s": session_id}).fetchall():
        check_session_assignment(conn, pid)
