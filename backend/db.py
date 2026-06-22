from enum import Enum
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import UniqueConstraint, CheckConstraint
from sqlalchemy.sql import func

db = SQLAlchemy()

class Gender(Enum):
    male = "male"
    female = "female"
    non_binary = "non_binary"
    other = 'other'
    prefer_not_to_say = 'prefer_not_to_say'

class User(db.Model):
    """
    Represents a user in the system.

    Attributes:
        id (int): Primary key.
        last_name (str): User's last name.
        first_name (str): User's first name.
        password (str): Hashed password.
        bio (str): User's biography.
        photo_url (str): URL to the user's profile picture.
        is_admin (bool): Whether the user is a global administrator.
        date_of_birth (date): User's date of birth.
        created_at (date): Account creation date.
        email (str): Unique email address.
        gender (Gender): User's gender.
        phone_number (str): User's phone number.
        calendar_feed_token (str): Unique token for the iCal calendar feed.
        is_verified (bool): Whether the user's email has been verified.
    """
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    last_name = db.Column(db.VARCHAR(255), nullable=False)
    first_name = db.Column(db.VARCHAR(255), nullable=False)
    password = db.Column(db.VARCHAR(255), nullable=False)
    bio = db.Column(db.VARCHAR(255))
    photo_url = db.Column(db.VARCHAR(500), default='')
    is_admin = db.Column(db.BOOLEAN, default=False)
    date_of_birth = db.Column(db.DATE, nullable=False)
    created_at = db.Column(db.DATE, nullable=False, default=func.current_date())
    email = db.Column(db.VARCHAR(255), unique=True, nullable=False)
    gender = db.Column(db.Enum(Gender), default=Gender.prefer_not_to_say)
    phone_number = db.Column(db.String(20), default='')
    calendar_feed_token = db.Column(db.String(80), unique=True)
    is_verified = db.Column(db.BOOLEAN, default=False)

class Club(db.Model):
    """
    Represents a sports club.

    Attributes:
        id (int): Primary key.
        name (str): Name of the club.
        city (str): City where the club is located.
        created_at (date): Date the club was added to the system.
    """
    __tablename__ = 'club'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.VARCHAR(255), nullable=False)
    city = db.Column(db.VARCHAR(255))
    created_at = db.Column(db.DATE, nullable=False, default=func.current_date())

class Member(db.Model):
    """
    Represents a user's membership in a club.

    Attributes:
        id (int): Primary key.
        user_id (int): Foreign key to users.id.
        club_id (int): Foreign key to club.id.
        joined_at (date): Date the user joined the club.
        is_admin (bool): Whether the user is an administrator for this club.
        elo (int): User's ELO rating within the club.
        last_activity (datetime): Date/time of the user's last activity (for decay checks).
        decay_warning_sent (bool): Whether a decay warning email has been sent.
    """
    __tablename__ = 'member'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    club_id = db.Column(db.Integer, db.ForeignKey('club.id', ondelete='CASCADE'), nullable=False)
    joined_at = db.Column(db.DATE, nullable=False, default=func.current_date())
    is_admin = db.Column(db.BOOLEAN, default=False)
    elo = db.Column(db.INTEGER, default=0)
    last_activity = db.Column(db.DateTime, nullable=True)
    decay_warning_sent = db.Column(db.BOOLEAN, default=False)

    __table_args__ = (
        UniqueConstraint('user_id', 'club_id', name='uq_user_club_membership'),
    )

class Sport(db.Model):
    """
    Represents a sport (e.g., Tennis, Padel).

    Attributes:
        id (int): Primary key.
        name (str): Name of the sport.
        team_size (int): Number of players per team.
    """
    __tablename__ = 'sport'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.VARCHAR(255), nullable=False)
    team_size = db.Column(db.Integer, nullable=False)

class Ladder(db.Model):
    """
    Represents a ladder competition.

    Attributes:
        id (int): Primary key.
        sport_id (int): Foreign key to sport.id.
        club_id (int): Foreign key to club.id.
        name (str): Name of the ladder.
        start_date (date): Start date of the ladder.
        end_date (date): End date of the ladder.
        rules (str): Rules and description of the ladder.
        challenge_limit (int): Limit on how many positions away a team can challenge.
        gender_restriction (str): Optional gender restriction (e.g., "male").
        min_age (int): Optional minimum age for participants.
        max_age (int): Optional maximum age for participants.
    """
    __tablename__ = 'ladder'
    id = db.Column(db.Integer, primary_key=True)
    sport_id = db.Column(db.Integer, db.ForeignKey('sport.id'), nullable=False)
    club_id = db.Column(db.Integer, db.ForeignKey('club.id'))
    name = db.Column(db.VARCHAR(255), nullable=False)
    start_date = db.Column(db.DATE, nullable=False)
    end_date = db.Column(db.DATE, nullable=False)
    rules = db.Column(db.TEXT)
    challenge_limit = db.Column(db.Integer)

    # ── Join restrictions (NULL = no restriction) ──────────────────────────
    # Stored as the raw Gender enum value (e.g. "male", "female"). We keep
    # this as a plain string rather than db.Enum(Gender) so admins can later
    # add new options without a schema migration.
    gender_restriction = db.Column(db.VARCHAR(32), nullable=True)
    min_age = db.Column(db.Integer, nullable=True)
    max_age = db.Column(db.Integer, nullable=True)

    __table_args__ = (
        CheckConstraint('end_date >= start_date', name='check_ladder_dates'),
        CheckConstraint(
            '(min_age IS NULL) OR (min_age >= 0 AND min_age <= 120)',
            name='check_ladder_min_age_range',
        ),
        CheckConstraint(
            '(max_age IS NULL) OR (max_age >= 0 AND max_age <= 120)',
            name='check_ladder_max_age_range',
        ),
        CheckConstraint(
            '(min_age IS NULL) OR (max_age IS NULL) OR (max_age >= min_age)',
            name='check_ladder_age_order',
        ),
    )

class Team(db.Model):
    """
    Represents a team in a ladder.

    Attributes:
        id (int): Primary key.
        ladder_id (int): Foreign key to ladder.id.
        name (str): Name of the team.
        created_at (date): Date the team was created.
    """
    __tablename__ = 'team'
    id = db.Column(db.Integer, primary_key=True)
    ladder_id = db.Column(db.Integer, db.ForeignKey('ladder.id'), nullable=False)
    name = db.Column(db.VARCHAR(255), nullable=False)
    created_at = db.Column(db.DATE, nullable=False, default=func.current_date())

class TeamMember(db.Model):
    """
    Represents a member of a team.

    Attributes:
        id (int): Primary key.
        team_id (int): Foreign key to team.id.
        member_id (int): Foreign key to member.id.
    """
    __tablename__ = 'team_member'
    id = db.Column(db.Integer, primary_key=True)
    team_id = db.Column(db.Integer, db.ForeignKey('team.id'), nullable=False)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id', ondelete='CASCADE'), nullable=False)

    __table_args__ = (
        UniqueConstraint('team_id', 'member_id', name='uq_team_member'),
    )

class Availability(db.Model):
    """
    Represents a user's general availability on a specific date.

    Attributes:
        user_id (int): Foreign key to users.id, part of primary key.
        date (date): The date of availability, part of primary key.
        is_available (bool): Whether the user is available.
    """
    __tablename__ = 'availability'
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    date = db.Column(db.DATE, nullable=False, primary_key=True)
    is_available = db.Column(db.BOOLEAN, default=False)

class AvailabilitySlot(db.Model):
    """
    Represents a specific time slot of availability for a user.

    Attributes:
        id (int): Primary key.
        user_id (int): Foreign key to users.id.
        date (date): The date of the slot.
        start_time (time): Start time of availability.
        end_time (time): End time of availability.
        created_at (datetime): Timestamp when the slot was created.
    """
    __tablename__ = 'availability_slot'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    date = db.Column(db.DATE, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=func.now())

    __table_args__ = (
        UniqueConstraint('user_id', 'date', 'start_time', 'end_time', name='uq_availability_slot'),
        CheckConstraint('end_time > start_time', name='check_availability_slot_time_order'),
    )

class Match(db.Model):
    """
    Represents a match between two teams in a ladder.

    Attributes:
        id (int): Primary key.
        date (date): The date of the match.
        home_team_id (int): Foreign key to team.id for the home team.
        away_team_id (int): Foreign key to team.id for the away team.
        reported_by (int): Foreign key to users.id of the person who reported the result.
        scheduled_by (int): Foreign key to users.id of the person who scheduled the match.
        match_time (str): Time of the match (HH:MM).
        status (str): Current status of the match (pending, confirmed, completed, cancelled).
        home_confirmed (bool): Whether the home team has confirmed the result.
        away_confirmed (bool): Whether the away team has confirmed the result.
        elo_applied (bool): Whether ELO changes have been applied for this match.
        completed_at (datetime): Timestamp when the match was marked as completed.
        cancelled (bool): Whether the match was cancelled.
    """
    __tablename__ = 'match'
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DATE, nullable=False)
    home_team_id = db.Column(db.Integer, db.ForeignKey('team.id'), nullable=False)
    away_team_id = db.Column(db.Integer, db.ForeignKey('team.id'), nullable=False)
    reported_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    scheduled_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    match_time = db.Column(db.VARCHAR(5), nullable=True)
    status = db.Column(db.VARCHAR(20), nullable=False, default='pending')
    home_confirmed = db.Column(db.BOOLEAN, nullable=False, default=False)
    away_confirmed = db.Column(db.BOOLEAN, nullable=False, default=False)
    elo_applied = db.Column(db.BOOLEAN, nullable=False, default=False)
    completed_at = db.Column(db.DateTime)
    cancelled = db.Column(db.BOOLEAN, default=False)

    __table_args__ = (
        CheckConstraint('home_team_id != away_team_id', name='check_teams_not_same'),
        CheckConstraint("status IN ('pending', 'confirmed', 'completed', 'cancelled')", name='check_match_status'),
    )


class UserReminderSettings(db.Model):
    """
    Settings for match reminders for a specific user.

    Attributes:
        user_id (int): Foreign key to users.id, primary key.
        enabled (bool): Whether reminders are enabled.
        days_before (int): Number of days before the match to send a reminder.
        remind_hour (int): The hour of the day to send the reminder.
        channel (str): The channel to send the reminder through (site, email, both).
        updated_at (datetime): Timestamp of the last update to these settings.
    """
    __tablename__ = 'user_reminder_settings'

    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    enabled = db.Column(db.BOOLEAN, nullable=False, default=True)
    days_before = db.Column(db.INTEGER, nullable=False, default=1)
    remind_hour = db.Column(db.INTEGER, nullable=False, default=7)
    channel = db.Column(db.VARCHAR(10), nullable=False, default='site')
    updated_at = db.Column(db.DateTime, nullable=False, default=func.now(), onupdate=func.now())



class Score(db.Model):
    """
    Represents the score of a specific set in a match.

    Attributes:
        match_id (int): Foreign key to match.id, part of primary key.
        set (int): The set number, part of primary key.
        home_score (int): Score of the home team in this set.
        away_score (int): Score of the away team in this set.
    """
    __tablename__ = 'score'
    match_id = db.Column(db.Integer, db.ForeignKey('match.id', ondelete='CASCADE'), primary_key=True)
    set = db.Column(db.Integer, primary_key=True)
    home_score = db.Column(db.Integer, nullable=False)
    away_score = db.Column(db.Integer, nullable=False)

    __table_args__ = (
        CheckConstraint('home_score >= 0 AND away_score >= 0', name='check_positive_scores'),
    )

class PasswordResetToken(db.Model):
    """
    Represents a token for password reset.

    Attributes:
        id (int): Primary key.
        user_id (int): Foreign key to users.id.
        token (str): The unique reset token.
        expires_at (datetime): Expiration timestamp.
        created_at (date): Creation date.
        used (bool): Whether the token has been used.
    """
    __tablename__ = 'password_reset_token'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    token = db.Column(db.TEXT, nullable=False, unique=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DATE, nullable=False, default=func.current_date())
    used = db.Column(db.BOOLEAN, default=False)

class EmailVerificationToken(db.Model):
    """
    Represents a token for email verification.

    Attributes:
        id (int): Primary key.
        user_id (int): Foreign key to users.id.
        token (str): The unique verification token.
        new_email (str): The new email address (if changing).
        expires_at (datetime): Expiration timestamp.
        created_at (datetime): Creation timestamp.
        used (bool): Whether the token has been used.
    """
    __tablename__ = 'email_verification_token'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    token = db.Column(db.TEXT, nullable=False, unique=True)
    new_email = db.Column(db.VARCHAR(255), nullable=True) # Used when changing email
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=func.now())
    used = db.Column(db.BOOLEAN, default=False)

class Request(db.Model):
    """
    Represents a request for a club.

    Attributes:
        club_id (int): Foreign key to club.id, part of primary key.
        user_id (int): Foreign key to users.id, part of primary key.
        expires_at (datetime): Expiration timestamp.
        accepted (bool): Whether the request was accepted.
    """
    __tablename__ = 'request'
    club_id = db.Column(db.Integer, db.ForeignKey('club.id', ondelete='CASCADE'), primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    accepted = db.Column(db.BOOLEAN, default=False)

class ClubRequest(db.Model):
    """
    Represents a request to create a new club.

    Attributes:
        id (int): Primary key.
        user_id (int): Foreign key to users.id.
        club_name (str): Requested club name.
        city (str): City of the requested club.
        motivation (str): Motivation for the request.
        status (str): Status of the request (pending, approved, rejected).
        created_at (date): Creation date.
        attachments (str): JSON string of attachments.
        seen (bool): Whether the request notification has been dismissed by an admin.
    """
    __tablename__ = 'club_request'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    club_name = db.Column(db.VARCHAR(255), nullable=False)
    city = db.Column(db.VARCHAR(255), nullable=False)
    motivation = db.Column(db.TEXT)
    status = db.Column(db.VARCHAR(50), nullable=False, default='pending')  # pending / approved / rejected
    created_at = db.Column(db.DATE, nullable=False, default=func.current_date())
    # JSON list of {filename, mimetype, data_b64}
    attachments = db.Column(db.TEXT, nullable=True)
    seen = db.Column(db.BOOLEAN, nullable=False, default=False)

class JoinRequest(db.Model):
    """
    A user requesting to join an existing club.

    Attributes:
        id (int): Primary key.
        user_id (int): Foreign key to users.id.
        club_id (int): Foreign key to club.id.
        motivation (str): Motivation for the request.
        status (str): Status of the request (pending, approved, rejected).
        created_at (date): Creation date.
        seen (bool): Whether the request has been seen by an admin.
    """
    __tablename__ = 'join_request'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    club_id = db.Column(db.Integer, db.ForeignKey('club.id', ondelete='CASCADE'), nullable=False)
    motivation = db.Column(db.TEXT)
    status = db.Column(db.VARCHAR(50), nullable=False, default='pending')  # pending / approved / rejected
    created_at = db.Column(db.DATE, nullable=False, default=func.current_date())
    seen = db.Column(db.BOOLEAN, nullable=False, default=False)

    __table_args__ = (
        UniqueConstraint('user_id', 'club_id', name='uq_join_request_user_club'),
    )

class TeamEvent(db.Model):
    """
    Represents an event or notification related to a team.

    Attributes:
        id (int): Primary key.
        team_id (int): Foreign key to team.id.
        actor_id (int): Foreign key to users.id of the person who initiated the event.
        target_id (int): Foreign key to users.id of the person the event is directed to.
        action (str): The type of action (e.g., joined, left, invite).
        status (str): Optional status for stateful events like 'invite' (pending, accepted, rejected).
        read (bool): Whether the notification has been read.
        notification_dismissed (bool): Whether an actionable notification was dismissed.
        created_at (datetime): Timestamp when the event was created.
    """
    __tablename__ = 'team_event'
    id         = db.Column(db.Integer, primary_key=True)
    team_id    = db.Column(db.Integer, db.ForeignKey('team.id', ondelete='CASCADE'), nullable=False)
    actor_id   = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    target_id  = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    action     = db.Column(db.VARCHAR(50), nullable=False)
    status     = db.Column(db.VARCHAR(20), nullable=True)
    read       = db.Column(db.Boolean, nullable=False, default=False)
    notification_dismissed = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=func.now())

class FriendlyMatch(db.Model):
    """
    Represents a friendly match outside of a ladder.

    Attributes:
        id (int): Primary key.
        sport_id (int): Foreign key to sport.id.
        created_by (int): Foreign key to users.id of the creator.
        played_at (datetime): Timestamp when the match is played.
        duration_minutes (int): Duration of the match in minutes.
        status (str): Status of the match (pending, accepted, rejected, completed, confirmed, cancelled).
        rules_text (str): Rules for the friendly match.
        notes (str): Additional notes.
        reported_by (int): Foreign key to users.id of the person who reported the result.
        confirmed_by (int): Foreign key to users.id of the person who confirmed the result.
        created_at (datetime): Creation timestamp.
    """
    __tablename__ = 'friendly_match'

    id = db.Column(db.Integer, primary_key=True)
    sport_id = db.Column(db.Integer, db.ForeignKey('sport.id'), nullable=False)

    created_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    played_at = db.Column(db.DateTime, nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False, default=90)

    status = db.Column(db.VARCHAR(20), nullable=False, default='pending')  # pending / accepted / rejected / completed / confirmed / cancelled
    rules_text = db.Column(db.TEXT, nullable=True)
    notes = db.Column(db.TEXT, nullable=True)

    reported_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    confirmed_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)

    created_at = db.Column(db.DateTime, nullable=False, default=func.now())


class FriendlyMatchPlayer(db.Model):
    """
    Represents a player's participation and response status for a friendly match.

    Attributes:
        id (int): Primary key.
        friendly_match_id (int): Foreign key to friendly_match.id.
        user_id (int): Foreign key to users.id.
        side (str): Side the player is on (A or B).
        response_status (str): Player's response status (pending, accepted, rejected).
        responded_at (datetime): Timestamp of the response.
        notification_dismissed (bool): Whether the pending invite notification was dismissed.
    """
    __tablename__ = 'friendly_match_player'

    id = db.Column(db.Integer, primary_key=True)
    friendly_match_id = db.Column(db.Integer, db.ForeignKey('friendly_match.id', ondelete='CASCADE'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    side = db.Column(db.VARCHAR(1), nullable=False)  # A / B
    response_status = db.Column(db.VARCHAR(20), nullable=False, default='pending')  # pending / accepted / rejected
    responded_at = db.Column(db.DateTime, nullable=True)
    notification_dismissed = db.Column(db.Boolean, nullable=False, default=False)

    __table_args__ = (
        UniqueConstraint('friendly_match_id', 'user_id', name='uq_friendly_match_player'),
        CheckConstraint("side IN ('A', 'B')", name='check_friendly_side'),
        CheckConstraint(
            "response_status IN ('pending', 'accepted', 'rejected')",
            name='check_friendly_match_player_response_status',
        ),
    )


class FriendlyMatchSet(db.Model):
    """
    Represents the score of a specific set in a friendly match.

    Attributes:
        friendly_match_id (int): Foreign key to friendly_match.id, part of primary key.
        set (int): Set number, part of primary key.
        side_a_score (int): Score of side A in this set.
        side_b_score (int): Score of side B in this set.
    """
    __tablename__ = 'friendly_match_set'

    friendly_match_id = db.Column(
        db.Integer,
        db.ForeignKey('friendly_match.id', ondelete='CASCADE'),
        primary_key=True
    )
    set = db.Column(db.Integer, primary_key=True)
    side_a_score = db.Column(db.Integer, nullable=False)
    side_b_score = db.Column(db.Integer, nullable=False)

    __table_args__ = (
        CheckConstraint('side_a_score >= 0 AND side_b_score >= 0', name='check_friendly_positive_scores'),
    )


class MatchReminder(db.Model):
    """
    Represents a reminder sent to a user about an upcoming match.

    Attributes:
        id (int): Primary key.
        match_id (int): Foreign key to match.id.
        user_id (int): Foreign key to users.id.
        remind_at (datetime): Scheduled time for the reminder.
        channel (str): Channel to send the reminder through.
        sent (bool): Whether the reminder has been sent.
        created_at (datetime): Creation timestamp.
    """
    __tablename__ = 'match_reminder'

    id = db.Column(db.Integer, primary_key=True)
    match_id = db.Column(db.Integer, db.ForeignKey('match.id', ondelete='CASCADE'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    remind_at = db.Column(db.DateTime, nullable=False)
    channel = db.Column(db.VARCHAR(10), nullable=False, default='site')
    sent = db.Column(db.BOOLEAN, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=func.now())

    __table_args__ = (
        UniqueConstraint('match_id', 'user_id', name='uq_match_reminder_per_user'),
        CheckConstraint("channel IN ('email', 'site', 'both')", name='check_reminder_channel'),
    )



def apply_match_result(match_id: int):
    """
    Apply match result with advanced ELO calculation:
    - Uses competitive gaming formula for team ELO (0.7*better + 0.3*worse)
    - Adjusts K-factor based on score margin (capped at 1.0)
    - Updates last_activity timestamp for all participating members
    """
    from elo import calculate_team_elo, calculate_margin_multiplier, calculate_elo_change
    from datetime import datetime, timezone

    match = db.session.get(Match, match_id)
    if not match:
        return False

    # Prevent duplicate rating updates when result endpoint is called twice.
    if match.elo_applied:
        return False

    # Get all scores for this match
    scores = Score.query.filter_by(match_id=match.id).all()
    if not scores:
        return False

    # Calculate total score to determine winner
    home_total = sum(s.home_score for s in scores)
    away_total = sum(s.away_score for s in scores)

    # Determine winner and loser teams
    if home_total > away_total:
        winner_team_id = match.home_team_id
        loser_team_id = match.away_team_id
        margin_multiplier = calculate_margin_multiplier(home_total, away_total)
    elif away_total > home_total:
        winner_team_id = match.away_team_id
        loser_team_id = match.home_team_id
        margin_multiplier = calculate_margin_multiplier(away_total, home_total)
    else:
        # Draw - no ELO change
        return False

    # Get team members
    winner_members = Member.query.join(TeamMember).filter(TeamMember.team_id == winner_team_id).all()
    loser_members = Member.query.join(TeamMember).filter(TeamMember.team_id == loser_team_id).all()

    if not winner_members or not loser_members:
        return False

    # Calculate team ELOs before match using competitive gaming formula
    winner_team_elo = calculate_team_elo(
        max((m.elo or 0) for m in winner_members),
        min((m.elo or 0) for m in winner_members)
    )
    loser_team_elo = calculate_team_elo(
        max((m.elo or 0) for m in loser_members),
        min((m.elo or 0) for m in loser_members)
    )

    # Update each winner's ELO
    now = datetime.now(timezone.utc)
    for member in winner_members:
        member_elo_change = calculate_elo_change(
            member.elo or 0,
            loser_team_elo,
            won=True,
            margin_multiplier=margin_multiplier
        )
        member.elo = int((member.elo or 0) + member_elo_change)
        member.last_activity = now

    # Update each loser's ELO
    for member in loser_members:
        member_elo_change = calculate_elo_change(
            member.elo or 0,
            winner_team_elo,
            won=False,
            margin_multiplier=margin_multiplier
        )
        member.elo = int((member.elo or 0) + member_elo_change)
        member.last_activity = now

    match.elo_applied = True
    db.session.commit()
    return True
