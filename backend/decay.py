
"""
ELO Decay System
Handles automatic ELO reduction for inactive teams/players and sends notifications.
"""

from datetime import datetime, timezone, timedelta
from db import db, Member, TeamMember, Team, Ladder, TeamEvent, User
from flask_mail import Message

# Constants (in seconds)
FOUR_WEEKS_SECONDS = 28 * 24 * 60 * 60
THREE_WEEKS_SECONDS = 21 * 24 * 60 * 60
DECAY_RATE_PER_DAY = 2  # ELO points per day


def _get_active_teams_for_member(member_id: int):
    """
    Gets all teams that the member is part of where the ladder is still active.

    Args:
        member_id (int): The ID of the member.

    Returns:
        list[Team]: A list of active Team objects.
    """
    member = db.session.get(Member, member_id)
    if not member:
        return []

    today = datetime.now(timezone.utc).date()

    teams = (
        db.session.query(Team)
        .join(TeamMember, TeamMember.team_id == Team.id)
        .join(Ladder, Ladder.id == Team.ladder_id)
        .filter(
            TeamMember.member_id == member_id,
            Ladder.end_date >= today  # Ladder is still active
        )
        .all()
    )
    return teams


def _send_decay_warning_email(member_id: int, mail, app):
    """
    Sends an email warning about upcoming ELO decay.

    Args:
        member_id (int): The ID of the member.
        mail (Mail): The Flask-Mail instance.
        app (Flask): The Flask application instance.
    """
    from auth import mail

    member = db.session.get(Member, member_id)
    if not member:
        return

    user = db.session.get(User, member.user_id)
    if not user:
        return

    try:
        msg = Message(
            subject="⚠️ Je ELO-score gaat dalen / Your ELO rating will start declining",
            recipients=[user.email],
            html=f"""
            <div style="font-family: sans-serif; max-width: 480px; margin: auto;">
                <p>Beste {user.first_name},</p>
                <p>Je hebt de afgelopen 3 weken geen wedstrijden gespeeld met je team. Over één week zal je ELO-score beginnen te dalen met 2 punten per dag.</p>
                <p>Om dit te voorkomen kun je een nieuwe wedstrijd spelen om je laatste activiteit bij te werken.</p>
                <br>
                <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 1.5rem 0;" />
                <br>
                <p>Hi {user.first_name},</p>
                <p>You haven't played in your team for the past 3 weeks. In one week, your ELO rating will start declining by 2 points per day.</p>
                <p>To prevent decay, please play a match and increase your last activity timestamp.</p>
                <p>Best regards / Met vriendelijke groet,<br>MatchUp Team</p>
            </div>
            """
        )
        mail.send(msg)
    except Exception as e:
        print(f"Failed to send decay warning email to {user.email}: {str(e)}")


def _create_decay_warning_event(member_id: int):
    """
    Creates a team event notification for decay warning.

    Args:
        member_id (int): The ID of the member.
    """
    member = db.session.get(Member, member_id)
    if not member:
        return

    teams = _get_active_teams_for_member(member_id)
    for team in teams:
        event = TeamEvent(
            team_id=team.id,
            actor_id=member.user_id,
            target_id=member.user_id,
            action="elo_decay_warning",
            read=False
        )
        db.session.add(event)

    db.session.commit()


def _now_naive_local():
    """
    Gets the current naive local datetime.
    Psycopg converts tz-aware values to server-local when writing to
    TIMESTAMP-without-tz columns, so reads come back as local naive.

    Returns:
        datetime: The current local naive datetime.
    """
    return datetime.now()


def check_decay_warnings(app, mail):
    """
    Checks all active members for decay warning eligibility.
    Sends warnings to members inactive for exactly 3 weeks.

    Args:
        app (Flask): The Flask application instance.
        mail (Mail): The Flask-Mail instance.
    """
    now = _now_naive_local()
    three_weeks_ago = now - timedelta(seconds=THREE_WEEKS_SECONDS)

    # Find members with last_activity approximately 3 weeks ago (within 12-hour window)
    # and who haven't received a warning yet
    three_weeks_minus_12h = three_weeks_ago - timedelta(hours=12)
    three_weeks_plus_12h = three_weeks_ago + timedelta(hours=12)

    members = (
        db.session.query(Member)
        .filter(
            Member.last_activity != None,
            Member.last_activity >= three_weeks_minus_12h,
            Member.last_activity <= three_weeks_plus_12h,
            Member.decay_warning_sent == False
        )
        .all()
    )

    for member in members:
        # Verify member is still in an active ladder
        active_teams = _get_active_teams_for_member(member.id)
        if not active_teams:
            continue

        # Send email warning
        _send_decay_warning_email(member.id, mail, app)

        # Create team event notification
        _create_decay_warning_event(member.id)

        # Mark warning as sent
        member.decay_warning_sent = True
        db.session.add(member)

    db.session.commit()


def apply_decay_if_needed():
    """
    Checks all members for decay eligibility and applies decay.
    Members inactive for 4+ weeks lose 2 ELO per day of inactivity.
    """
    now = _now_naive_local()
    four_weeks_ago = now - timedelta(seconds=FOUR_WEEKS_SECONDS)

    # Find members who should have decay applied
    members_needing_decay = (
        db.session.query(Member)
        .filter(
            Member.last_activity != None,
            Member.last_activity <= four_weeks_ago,
            Member.elo > 0  # Don't go below 0
        )
        .all()
    )

    for member in members_needing_decay:
        if not member.last_activity:
            continue

        # last_activity comes back from the DB as naive local-time, matching `now` above.
        days_inactive = (now - member.last_activity).total_seconds() / (24 * 60 * 60)

        # Calculate decay: -2 per day, but only count full days beyond 4 weeks
        four_weeks_days = 28
        extra_days = max(0, int(days_inactive) - four_weeks_days)
        decay_amount = extra_days * DECAY_RATE_PER_DAY

        if decay_amount > 0:
            new_elo = max(0, (member.elo or 0) - decay_amount)
            member.elo = new_elo

            # Optional: Reset warning flag when decay is applied
            # so member can receive another warning if they return and go inactive again
            member.decay_warning_sent = False

            db.session.add(member)

    db.session.commit()


def check_decay_for_active_ladders(app, mail):
    """
    Main entry point for decay checking.
    Should be called once per day via APScheduler.

    Args:
        app (Flask): The Flask application instance.
        mail (Mail): The Flask-Mail instance.
    """
    try:
        # First check and send warnings
        check_decay_warnings(app, mail)

        # Then apply decay for those past 4 weeks
        apply_decay_if_needed()

        print("[ELO Decay] Daily decay check completed successfully")
    except Exception as e:
        print(f"[ELO Decay] Error during decay check: {str(e)}")

