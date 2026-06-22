from flask import Flask, jsonify
import click
import os
from flask_cors import CORS
from flask_mail import Mail
from flask_migrate import Migrate
from config import config_data as config
from apscheduler.schedulers.background import BackgroundScheduler
from db import db
from auth import mail
from seed import seed_fake_matchmaking_data
from utils import ensure_default_sports
from routes import _auth, admin, club, match, profile, friendly_matches, calendar, teams, notifications, availability, ladders
from scheduler import start_scheduler

mail = Mail()

def create_app(test_config=None):
    app = Flask(__name__)
    CORS(app)

    migrate = Migrate(app, db)

    # Default config
    app.config.from_mapping(
        DEBUG=config["debug"],
        SQLALCHEMY_DATABASE_URI=config["db_connstr"],
        SQLALCHEMY_TRACK_MODIFICATIONS=False,

        MAIL_SERVER=config["mail_server"],
        MAIL_PORT=config["mail_port"],
        MAIL_USE_TLS=True,
        MAIL_USERNAME=config["mail_username"],
        MAIL_PASSWORD=config["mail_password"],
        MAIL_DEFAULT_SENDER=config["mail_sender"],
    )

    # Test config overrides everything
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    mail.init_app(app)

    # Initialize APScheduler for ELO decay checks
    scheduler = BackgroundScheduler()

    def init_scheduler():
        from decay import check_decay_for_active_ladders
        # Schedule daily decay check at 01:00 CET (00:00 UTC+1, but we use UTC here)
        # For UTC, this is 00:00. Adjust if needed for different timezone
        scheduler.add_job(
            check_decay_for_active_ladders,
            'cron',
            hour=1,
            minute=0,
            args=[app, mail],
            id='elo_decay_check',
            name='ELO Decay Check',
            replace_existing=True
        )
        if not scheduler.running:
            scheduler.start()

    # Only start scheduler if not in test mode
    if not test_config:
        with app.app_context():
            init_scheduler()

    app.register_blueprint(_auth.auth_bp, url_prefix="/api/auth")
    app.register_blueprint(admin.admin_bp, url_prefix="/api/admin")
    app.register_blueprint(calendar.calendar_bp, url_prefix="/api/calendar")
    app.add_url_rule(
        "/api/calendar.ics",
        endpoint="calendar_ics_download",
        view_func=calendar.download_calendar_ics,
        methods=["GET"],
    )
    app.register_blueprint(club.club_bp, url_prefix="/api/clubs")
    app.register_blueprint(match.match_bp, url_prefix="/api/matches")
    app.register_blueprint(profile.profile_bp, url_prefix="/api/profile")
    app.register_blueprint(friendly_matches.friendly_matches_bp, url_prefix="/api")
    app.register_blueprint(teams.teams_bp, url_prefix="/api/teams")
    app.register_blueprint(notifications.notifications_bp, url_prefix="/api/notifications")
    app.register_blueprint(availability.availability_bp, url_prefix="/api/availability")
    app.register_blueprint(ladders.ladders_bp, url_prefix="/api/ladders")

    with app.app_context():
        db.create_all()
        ensure_default_sports()
    if not app.debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        start_scheduler(app, mail)

    @app.get("/")
    def root():
        """
        Root endpoint to check if the backend is running.

        Returns:
            dict: A status message.
        """
        return {"status": "MatchUp backend ok"}

    @app.get("/api/health")
    def health():
        """
        Health check endpoint for monitoring.

        Returns:
            Response: JSON response with status 'ok' and HTTP 200.
        """
        return jsonify({"status": "ok"})

    @app.cli.command("seed-fake-data")
    @click.option("--teams", default=50, show_default=True, type=int, help="Number of teams to generate.")
    @click.option("--team-size", default=2, show_default=True, type=int, help="Players per team.")
    @click.option("--days-ahead", default=21, show_default=True, type=int, help="Availability horizon in days.")
    @click.option("--reset", is_flag=True, help="Delete existing rows before seeding.")
    @click.option("--create-matches/--no-create-matches", default=True, show_default=True, help="Also create pending matches using matchmaking.")
    @click.option("--max-matches", default=25, show_default=True, type=int, help="Max pending matches to generate when create-matches is enabled.")
    @click.option("--max-elo-gap", default=None, type=int, help="Optional ELO-gap filter for generated matches.")
    @click.option("--club-name", default="Seed Club", show_default=True, type=str)
    @click.option("--ladder-name", default="Seed Ladder", show_default=True, type=str)
    def seed_fake_data_cmd(teams, team_size, days_ahead, reset, create_matches, max_matches, max_elo_gap, club_name, ladder_name):
        """
        Populate the database with realistic demo data for matchmaking tests.

        Args:
            teams (int): Number of teams to generate.
            team_size (int): Players per team.
            days_ahead (int): Availability horizon in days.
            reset (bool): If True, delete existing rows before seeding.
            create_matches (bool): If True, also create pending matches using matchmaking.
            max_matches (int): Max pending matches to generate when create-matches is enabled.
            max_elo_gap (int): Optional ELO-gap filter for generated matches.
            club_name (str): Name of the club to create.
            ladder_name (str): Name of the ladder to create.
        """
        try:
            result = seed_fake_matchmaking_data(
                team_count=teams,
                team_size=team_size,
                days_ahead=days_ahead,
                reset=reset,
                club_name=club_name,
                ladder_name=ladder_name,
                create_matches=create_matches,
                max_matches=max_matches,
                max_elo_gap=max_elo_gap,
            )
            click.echo(
                f"Seeded ladder {result['ladder_id']} with {result['teams']} teams, "
                f"{result['users']} users, {result['availability_rows']} availability rows "
                f"and {result['matches_created']} pending matches."
            )
            click.echo(
                f"Demo admin login: {result['demo_admin_email']} / {result['demo_admin_password']}"
            )
        except Exception as exc:
            db.session.rollback()
            raise click.ClickException(str(exc)) from exc

    return app
