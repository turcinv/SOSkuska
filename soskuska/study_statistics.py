"""Read-only statistics over saved history; no Tk or extra dependencies."""
from datetime import date, timedelta

PERIODS = {"Last 7 days": 7, "Last 30 days": 30, "All time": None}
RATINGS = ("Again", "Hard", "Good", "Easy")


def weakest_practice_topic(db, *, today=None):
    """Pick a live topic by its lowest accuracy over 30 local calendar days."""
    today = today or date.today()
    start = today - timedelta(days=PERIODS["Last 30 days"] - 1)
    # Score the saved answers. Only count items whose original question still
    # belongs to a topic matching the snapshot's name and subject.
    row = db.execute("""
        WITH scores AS (
            SELECT s.id AS subject_id, s.name AS subject_name,
                   t.id AS topic_id, t.name AS topic_name, COUNT(*) AS questions,
                   SUM(CASE WHEN i.selected_option=i.correct_option THEN 1 ELSE 0 END) AS correct
            FROM practice_attempts a
            JOIN practice_items i ON i.attempt_id=a.id
            JOIN questions q ON q.id=i.question_id AND q.subject_id=a.subject_id
            JOIN topics t ON t.id=q.topic_id AND t.subject_id=a.subject_id AND t.name=i.topic_name
            JOIN subjects s ON s.id=a.subject_id
            WHERE a.status='completed' AND study_local_day(a.completed_at) BETWEEN ? AND ?
            GROUP BY s.id, t.id
        )
        SELECT * FROM scores WHERE correct < questions
        ORDER BY 1.0 * correct / questions, (questions - correct) DESC, subject_id, topic_id
        LIMIT 1
        """, (start.isoformat(), today.isoformat())).fetchone()
    return dict(row) if row is not None else None


def statistics_report(db, period="Last 7 days", *, today=None):
    """Return one consistent snapshot. UTC events are bucketed in system local time.

    Focus sessions already store a local save date. All ranges include today and
    exclude future calendar days. All-time totals keep full history; the daily
    chart contains at most the latest 30 days. This function never writes data.
    """
    if period not in PERIODS:
        raise ValueError("Choose Last 7 days, Last 30 days or All time.")
    today = today or date.today()
    days = PERIODS[period]
    start = today - timedelta(days=days - 1) if days else None
    end_text = today.isoformat()
    start_text = start.isoformat() if start else "0001-01-01"
    params = (start_text, end_text)
    # A deferred read transaction keeps all aggregates on the same SQLite
    # snapshot without taking a write lock or altering the database schema.
    with db:
        db.execute("BEGIN")
        # A period can have no topic results even when earlier completed tests exist.
        has_practice_history = bool(db.execute(
            "SELECT EXISTS(SELECT 1 FROM practice_attempts WHERE status='completed')").fetchone()[0])
        focus = [dict(row) for row in db.execute("""
            SELECT day, SUM(seconds) AS seconds, COUNT(*) AS sessions
            FROM sessions WHERE seconds>0 AND day BETWEEN ? AND ?
            GROUP BY day ORDER BY day""", params)]
        practice = [dict(row) for row in db.execute("""
            SELECT study_local_day(a.completed_at) AS day, a.subject_id,
                   CASE WHEN a.subject_id IS NULL THEN a.subject_name ELSE s.name END AS name,
                   COUNT(*) AS attempts, SUM(a.question_count) AS questions,
                   SUM(COALESCE(i.answered,0)) AS answered,
                   SUM(COALESCE(i.correct,0)) AS correct
            FROM practice_attempts a LEFT JOIN (
                SELECT attempt_id,
                    SUM(selected_option IS NOT NULL) AS answered,
                    SUM(CASE WHEN selected_option=correct_option THEN 1 ELSE 0 END) AS correct
                FROM practice_items GROUP BY attempt_id
            ) i ON i.attempt_id=a.id
            LEFT JOIN subjects s ON s.id=a.subject_id
            WHERE a.status='completed' AND study_local_day(a.completed_at) BETWEEN ? AND ?
            GROUP BY day, a.subject_id, CASE WHEN a.subject_id IS NULL THEN a.subject_name END
            ORDER BY day""", params)]
        reviews = [dict(row) for row in db.execute("""
            SELECT study_local_day(reviewed_at) AS day, rating, COUNT(*) AS count
            FROM review_events WHERE study_local_day(reviewed_at) BETWEEN ? AND ?
            GROUP BY day,rating ORDER BY day,rating""", params)]
        subjects = [dict(row) for row in db.execute("""
            SELECT s.subject_id,
                   CASE WHEN s.subject_id IS NOT NULL THEN p.name ELSE s.subject_name END AS name,
                   SUM(s.seconds) AS seconds, COUNT(*) AS sessions
            FROM sessions s LEFT JOIN subjects p ON p.id=s.subject_id
            WHERE s.seconds>0 AND s.day BETWEEN ? AND ?
            GROUP BY s.subject_id, CASE WHEN s.subject_id IS NULL THEN s.subject_name END
            ORDER BY seconds DESC, name COLLATE NOCASE""", params)]
        # Use the topic saved with each practice item. Renaming or deleting a bank item
        # should not change what an earlier test covered.
        # Match live destinations separately from the historical counts.
        topics = [dict(row) for row in db.execute("""
            WITH topic_attempts AS (
                SELECT a.subject_id, a.subject_name, i.topic_name, a.id AS attempt_id,
                       study_utc_key(a.completed_at) AS completed_key,
                       SUM(CASE WHEN i.selected_option=i.correct_option THEN 1 ELSE 0 END) AS correct,
                       SUM(CASE WHEN i.selected_option<>i.correct_option THEN 1 ELSE 0 END) AS wrong,
                       COUNT(*) - COUNT(i.selected_option) AS unanswered
                FROM practice_attempts a JOIN practice_items i ON i.attempt_id=a.id
                WHERE a.status='completed' AND study_local_day(a.completed_at) BETWEEN ? AND ?
                GROUP BY a.id, i.topic_name
            ), ranked AS (
                SELECT *, ROW_NUMBER() OVER (
                    PARTITION BY subject_id, subject_name, topic_name
                    ORDER BY (wrong + unanswered > 0) DESC, completed_key DESC, attempt_id DESC
                ) AS position
                FROM topic_attempts
            )
            SELECT ranked.subject_id, subject_name, topic_name, SUM(correct) AS correct,
                   SUM(wrong) AS wrong, SUM(unanswered) AS unanswered,
                   MAX(CASE WHEN position=1 AND wrong + unanswered > 0 THEN attempt_id END) AS review_attempt_id,
                   t.id AS bank_topic_id,
                   CASE WHEN EXISTS (SELECT 1 FROM questions q WHERE q.topic_id=t.id)
                       THEN t.id END AS practice_topic_id
            FROM ranked LEFT JOIN topics t ON t.subject_id=ranked.subject_id AND t.name=ranked.topic_name
            GROUP BY ranked.subject_id, subject_name, topic_name, t.id
            ORDER BY SUM(wrong + unanswered) DESC, subject_name COLLATE NOCASE,
                     topic_name COLLATE NOCASE, ranked.subject_id, subject_name, topic_name""", params)]
    rating_counts = {rating: 0 for rating in RATINGS}
    for row in reviews:
        rating_counts[row["rating"]] += row["count"]
    chart_start = start or today - timedelta(days=29)
    by_day = {}
    for offset in range((today - chart_start).days + 1):
        day = (chart_start + timedelta(days=offset)).isoformat()
        by_day[day] = {"day": day, "seconds": 0, "practice": 0, "reviews": 0}
    for row in focus:
        if row["day"] in by_day:
            by_day[row["day"]]["seconds"] = row["seconds"]
    practice_subjects = {}
    for row in practice:
        if row["day"] in by_day:
            by_day[row["day"]]["practice"] += row["attempts"]
        # Live subjects follow their ID/current name. Deleted rows retain the saved name.
        subject = practice_subjects.setdefault(
            (row["subject_id"], row["name"]),
            dict(subject_id=row["subject_id"], name=row["name"], attempts=0, questions=0, correct=0))
        for field in ("attempts", "questions", "correct"):
            subject[field] += row[field]
    for row in reviews:
        if row["day"] in by_day:
            by_day[row["day"]]["reviews"] += row["count"]
    questions = sum(row["questions"] for row in practice)
    correct = sum(row["correct"] for row in practice)
    return {
        "period": period, "start_day": start.isoformat() if start else None,
        "end_day": end_text, "chart_start_day": chart_start.isoformat(),
        "focus_seconds": sum(row["seconds"] for row in focus),
        "sessions": sum(row["sessions"] for row in focus), "focus_days": len(focus),
        "practice_completed": sum(row["attempts"] for row in practice),
        "practice_questions": questions, "practice_correct": correct,
        "practice_answered": sum(row["answered"] for row in practice),
        "practice_accuracy": correct / questions * 100 if questions else None,
        "has_practice_history": has_practice_history,
        "reviews": sum(rating_counts.values()), "rating_counts": rating_counts,
        "focus_by_subject": subjects, "practice_by_subject": list(practice_subjects.values()),
        "daily": list(by_day.values()), "practice_by_topic": topics,
    }


def duration(seconds):
    """Keep sub-minute saved sessions visible instead of rounding to zero."""
    hours, rest = divmod(seconds, 3600)
    minutes, seconds = divmod(rest, 60)
    return f"{hours}h {minutes}m {seconds}s" if hours else f"{minutes}m {seconds}s"
