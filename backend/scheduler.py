from datetime import datetime, time, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from flask_mail import Message


def _ensure_pending_reminders(app):
    """
    Identifies confirmed matches that don't have a reminder record yet and creates them.
    Respects user notification settings.

    Args:
        app (Flask): The Flask application instance.
    """
    from db import Match, MatchReminder, Member, TeamMember, UserReminderSettings, db

    now = datetime.now()
    today = now.date()
    matches = (
        Match.query
        .filter(Match.status == "confirmed", Match.cancelled == False)
        .filter(Match.date >= today)
        .all()
    )

    if not matches:
        return

    for match in matches:
        user_rows = (
            db.session.query(Member.user_id)
            .join(TeamMember, TeamMember.member_id == Member.id)
            .filter(TeamMember.team_id.in_([match.home_team_id, match.away_team_id]))
            .all()
        )
        user_ids = {row[0] for row in user_rows}

        for user_id in user_ids:
            settings = db.session.get(UserReminderSettings, user_id)
            if not settings:
                settings = UserReminderSettings(
                    user_id=user_id,
                    enabled=True,
                    days_before=1,
                    remind_hour=7,
                    channel="site",
                )
                db.session.add(settings)

            if not settings.enabled:
                continue

            existing = MatchReminder.query.filter_by(
                match_id=match.id,
                user_id=user_id,
            ).first()
            if existing:
                continue

            remind_at = datetime.combine(match.date, time(settings.remind_hour, 0))
            remind_at -= timedelta(days=settings.days_before)
            if remind_at <= now:
                continue

            db.session.add(MatchReminder(
                match_id=match.id,
                user_id=user_id,
                remind_at=remind_at,
                channel=settings.channel,
                sent=False,
            ))

    db.session.commit()


def _send_due_reminders(app, mail):
    """
    Checks for reminders that are due to be sent and dispatches them via site or email.

    Args:
        app (Flask): The Flask application instance.
        mail (Mail): The Flask-Mail instance.
    """
    from db import Match, MatchReminder, User, UserReminderSettings, db

    with app.app_context():
        now = datetime.now()
        _ensure_pending_reminders(app)
        due = (
            MatchReminder.query
            .filter(MatchReminder.remind_at <= now, MatchReminder.sent == False)
            .all()
        )

        if not due:
            return

        for reminder in due:
            user = db.session.get(User, reminder.user_id)
            match = db.session.get(Match, reminder.match_id)

            settings = db.session.get(UserReminderSettings, reminder.user_id)
            if settings and not settings.enabled:
                reminder.sent = True
                continue

            if not user or not match or match.cancelled or match.status != "confirmed":
                reminder.sent = True
                continue

            match_date = match.date.strftime("%d/%m/%Y") if match.date else "?"
            team_info = f"Team {match.home_team_id} vs Team {match.away_team_id}"

            # site notification
            if reminder.channel in ("site", "both"):
                _create_site_notification(app, reminder, match, match_date, team_info)
            # email
            if reminder.channel in ("email", "both"):
                _send_email(mail, user, match_date, team_info, match.id)

            reminder.sent = True

        db.session.commit()


def _create_site_notification(app, reminder, match, match_date, team_info):
    """
    Creates a site notification event for a match reminder.

    Args:
        app (Flask): The Flask application instance.
        reminder (MatchReminder): The reminder object.
        match (Match): The match object.
        match_date (str): Formatted match date.
        team_info (str): Summary of teams involved.
    """
    from db import TeamEvent, db

    event = TeamEvent(
        team_id=match.home_team_id,   # link to the home team of the match
        actor_id=reminder.user_id,    # the user as the actor
        target_id=reminder.user_id,   # directed at the same user
        action="match_reminder",
        read=False,
    )
    db.session.add(event)


def _send_email(mail, user, match_date, team_info, match_id):
    """
    Sends a reminder email to a user.

    Args:
        mail (Mail): The Flask-Mail instance.
        user (User): The user object.
        match_date (str): Formatted match date.
        team_info (str): Summary of teams involved.
        match_id (int): The ID of the match.
    """
    try:
        msg = Message(
            subject=f"⏰ Herinnering: je wedstrijd op / Reminder: your match on {match_date}",
            recipients=[user.email],
            html=f"""
            <div style="font-family: sans-serif; max-width: 480px; margin: auto;">
                <h2 style="color: #4f46e5;">Match Herinnering / Match Reminder</h2>
                <p>Beste {user.first_name},</p>
                <p>
                    Dit is een herinnering voor je bevestigde wedstrijd op
                    <strong>{match_date}</strong>:
                </p>
                <p style="font-size: 1.1rem; font-weight: bold;">{team_info}</p>
                <br>
                <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 1.5rem 0;" />
                <br>
                <p>Hello {user.first_name},</p>
                <p>
                    This is a reminder for your confirmed match on
                    <strong>{match_date}</strong>:
                </p>
                <p style="font-size: 1.1rem; font-weight: bold;">{team_info}</p>
                <p style="color: #6b7280; font-size: 0.9rem;">Match #{match_id}</p>
                <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 1.5rem 0;" />
                <p style="color: #6b7280; font-size: 0.85rem;">
                    Je ontvangt deze e-mail omdat je herinneringen hebt ingeschakeld in MatchUp. Je kunt dit aanpassen in je profiel.
                    <br><br>
                    You received this email because your match reminder settings are enabled in MatchUp.
                    You can change them from your profile page.
                </p>
            </div>
            """,
        )
        mail.send(msg)
    except Exception as e:
        print(f"[scheduler] Failed to send mail to user {user.id}: {e}")


def start_scheduler(app, mail):
    """
    Initializes and starts the background scheduler for match reminders.

    Args:
        app (Flask): The Flask application instance.
        mail (Mail): The Flask-Mail instance.

    Returns:
        BackgroundScheduler: The started scheduler instance.
    """
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(
        func=_send_due_reminders,
        args=[app, mail],
        trigger="interval",
        minutes=1,
        id="reminder_job",
        replace_existing=True,
    )
    scheduler.start()
    return scheduler
