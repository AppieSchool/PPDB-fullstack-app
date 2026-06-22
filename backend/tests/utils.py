import jwt
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4
from unittest.mock import MagicMock
from werkzeug.security import generate_password_hash
from config import config_data as config
from db import (db,
    User, Club, Sport, Ladder, Member, Team, TeamMember,
    JoinRequest, Request, Availability, TeamEvent, PasswordResetToken, FriendlyMatch, FriendlyMatchPlayer, EmailVerificationToken
)

BASE_USER = {
    "first_name": "Alice",
    "last_name": "Wonder",
    "email": "alice.wonder@gmail.com",
    "date_of_birth": "1990-06-15",
    "password": "securepass1",
}

def make_user(email, first_name="Test", last_name="User", password=None,
              is_admin=False, feed_token=None):
    fname = first_name
    lname = last_name
    pwd = password if password else generate_password_hash("password123")

    u = User(
        first_name=fname,
        last_name=lname,
        email=email,
        password=pwd,
        date_of_birth=date(1995, 1, 1),
        created_at=date.today(),
        is_admin=is_admin,
        calendar_feed_token=feed_token,
        is_verified=True,
    )
    db.session.add(u)
    db.session.flush()
    return u

def make_club(name="Test Club", city="Antwerp"):
    c = Club(name=name, city=city, created_at=date.today())
    db.session.add(c)
    db.session.flush()
    return c

def make_club_with_admin(admin_user):
    club = make_club(name="TC Test", city="Antwerp")
    make_member(admin_user.id, club.id, is_admin=True)
    return club

def make_sport(name="Tennis", team_size=2):
    s = Sport(name=name, team_size=team_size)
    db.session.add(s)
    db.session.flush()
    return s

def make_ladder(sport_id, club_id=None, name="Ladder", start_date=None, end_date=None):
    l = Ladder(
        sport_id=sport_id,
        club_id=club_id,
        name=name,
        start_date=start_date or date.today(),
        end_date=end_date or (date.today() + timedelta(days=365)),
    )
    db.session.add(l)
    db.session.flush()
    return l

def make_member(user_id, club_id, is_admin=False, elo=1000, last_activity=None, decay_warning_sent=False):
    m = Member(
        user_id=user_id,
        club_id=club_id,
        joined_at=date.today(),
        is_admin=is_admin,
        elo=elo,
        last_activity=last_activity,
        decay_warning_sent=decay_warning_sent
    )
    db.session.add(m)
    db.session.flush()
    return m

def make_team(ladder_id, name="Team X"):
    t = Team(ladder_id=ladder_id, name=name, created_at=date.today())
    db.session.add(t)
    db.session.flush()
    return t

def make_team_member(team_id, member_id):
    tm = TeamMember(team_id=team_id, member_id=member_id)
    db.session.add(tm)
    db.session.flush()
    return tm

def make_join_request(user_id, club_id, status="pending", motivation="test"):
    jr = JoinRequest(user_id=user_id, club_id=club_id, motivation=motivation,
                     status=status, created_at=date.today())
    db.session.add(jr)
    db.session.flush()
    return jr

def make_legacy_request(user_id, club_id):
    r = Request(user_id=user_id, club_id=club_id, expires_at=date.today() + timedelta(days=14))
    db.session.add(r)
    db.session.flush()
    return r

def make_team_event(app, target_id, actor_email, read=False):
    with app.app_context():
        actor = make_user(actor_email, first_name="Actor", last_name="User")
        club = make_club(name=f"TC {actor_email[:6]}", city="Gent")
        sport = make_sport(name="Tennis", team_size=1)
        ladder = make_ladder(sport.id, club.id)
        team = make_team(ladder.id, "Team A")

        db.session.add(TeamEvent(
            team_id=team.id, actor_id=actor.id,
            target_id=target_id, action="joined", read=read,
        ))
        db.session.commit()

def register(client, payload=None):
    payload = payload or BASE_USER
    res = client.post("/api/auth/register", json=payload)
    assert res.status_code == 201, res.get_json()
    
    # Manually verify user for tests
    with client.application.app_context():
        user = User.query.filter_by(email=payload["email"]).first()
        if user:
            user.is_verified = True
            db.session.commit()
            
    return payload

def login(client, email=None, password=None):
    email = email or BASE_USER["email"]
    password = password or BASE_USER["password"]
    return client.post("/api/auth/login", json={"email": email, "password": password})

def auth_header(client_or_user, email=None, password=None):
    if isinstance(client_or_user, dict) and "email" in client_or_user:
        token = jwt.encode(
            {
                "sub": str(client_or_user.get("id", "1")),
                "email": client_or_user["email"],
                "first_name": client_or_user.get("first_name", "Test"),
                "is_admin": client_or_user.get("is_admin", False),
            },
            config.get("jwt_secret", "secret"),
            algorithm=config.get("jwt_algorithm", "HS256"),
        )
        return {"Authorization": f"Bearer {token}"}
    else:
        res = login(client_or_user, email, password)
        assert res.status_code == 200, res.get_json()
        return {"Authorization": f"Bearer {res.get_json()['token']}"}

def register_and_login(client, email="user.one@gmail.com", password="password123", first="Test", last="User", dob="1990-01-01"):
    client.post("/api/auth/register", json={
        "first_name": first, "last_name": last,
        "email": email, "date_of_birth": dob, "password": password,
    })
    # Manually verify user for tests
    with client.application.app_context():
        user = User.query.filter_by(email=email).first()
        if user:
            user.is_verified = True
            db.session.commit()
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.get_json()
    return {"Authorization": f"Bearer {res.get_json()['token']}"}

def register_user(client):
    payload = {
        "first_name": "John", "last_name": "Doe",
        "email": "john.doe@gmail.com", "date_of_birth": "1995-01-01", "password": "oldpassword123"
    }
    res = client.post("/api/auth/register", json=payload)
    assert res.status_code == 201, res.get_json()
    # Manually verify user for tests
    with client.application.app_context():
        user = User.query.filter_by(email=payload["email"]).first()
        if user:
            user.is_verified = True
            db.session.commit()
    return payload["email"], payload["password"]

def get_verification_token(client, user_id: int) -> str:
    with client.application.app_context():
        token_record = (
            EmailVerificationToken.query
            .filter_by(user_id=user_id)
            .order_by(EmailVerificationToken.created_at.desc())
            .first()
        )
        assert token_record is not None, "No verification token found in database"
        return token_record.token

def get_reset_token(client, email: str) -> str:
    with client.application.app_context():
        user = User.query.filter_by(email=email).first()
        assert user is not None, "User not found in database"
        token_record = (
            PasswordResetToken.query
            .filter_by(user_id=user.id)
            .order_by(PasswordResetToken.created_at.desc())
            .first()
        )
        assert token_record is not None, "No reset token found in database"
        return token_record.token

def expire_token(client, token: str):
    with client.application.app_context():
        token_record = PasswordResetToken.query.filter_by(token=token).first()
        assert token_record is not None, "Token to expire not found"
        token_record.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
        db.session.commit()

def fake_mail():
    return MagicMock()

def _unique_email(prefix: str) -> str:
    return f"{prefix}.{uuid4().hex[:10]}@gmail.com"

def _create_user(first_name: str, password: str = "password123", is_admin: bool = False):
    return make_user(
        email=_unique_email(first_name.lower()),
        first_name=first_name,
        password=generate_password_hash(password),
        is_admin=is_admin
    )

def setup_club_for_user(app, email=BASE_USER["email"]):
    with app.app_context():
        user = User.query.filter_by(email=email).first()
        club = make_club("Test Tennis Club", "Antwerp")
        make_member(user.id, club.id)
        db.session.commit()
        return user.id, club.id

def _seed_match_context(app):
    with app.app_context():
        sport = make_sport(name=f"Tennis-{uuid4().hex[:8]}", team_size=1)
        club = make_club(name=f"Club-{uuid4().hex[:8]}")
        ladder = make_ladder(sport.id, club.id, name=f"Ladder-{uuid4().hex[:8]}")

        u1, u2, u3 = _create_user("Home"), _create_user("Away"), _create_user("Other")
        m1 = make_member(u1.id, club.id, elo=1000)
        m2 = make_member(u2.id, club.id, elo=1000)
        m3 = make_member(u3.id, club.id, elo=1000)

        t1 = make_team(ladder.id, name=f"Team A {uuid4().hex[:6]}")
        t2 = make_team(ladder.id, name=f"Team B {uuid4().hex[:6]}")
        t3 = make_team(ladder.id, name=f"Team C {uuid4().hex[:6]}")

        make_team_member(t1.id, m1.id)
        make_team_member(t2.id, m2.id)
        make_team_member(t3.id, m3.id)

        db.session.commit()

        return {
            "u1_email": u1.email, "u2_email": u2.email, "u3_email": u3.email,
            "m1_id": m1.id, "m2_id": m2.id, "t1_id": t1.id, "t2_id": t2.id, "t3_id": t3.id,
            "ladder_id": ladder.id,
        }

def _login_headers(client, email, password="password123"):
    """Wrapper for legacy tests that use _login_headers."""
    return auth_header(client, email=email, password=password)

def _create_confirmed_match(client, ctx, date_str="2026-08-01"):
    headers_home = _login_headers(client, ctx["u1_email"])
    headers_away = _login_headers(client, ctx["u2_email"])

    create_res = client.post(
        "/api/matches",
        json={"date": date_str, "home_team_id": ctx["t1_id"], "away_team_id": ctx["t2_id"]},
        headers=headers_home,
    )
    assert create_res.status_code == 201
    match_id = create_res.get_json()["match_id"]

    r1 = client.post(f"/api/matches/{match_id}/confirm", headers=headers_home)
    assert r1.status_code == 200

    r2 = client.post(f"/api/matches/{match_id}/confirm", headers=headers_away)
    assert r2.status_code == 200
    assert r2.get_json()["status"] == "confirmed"

    return match_id, headers_home, headers_away

def _add_availability(user_id: int, *dates: date):
    for d in dates:
        db.session.add(Availability(user_id=user_id, date=d, is_available=True))

def _seed_ladder_with_teams(app):
    with app.app_context():
        sport = make_sport(name=f"Padel-{uuid4().hex[:8]}", team_size=2)
        club = make_club(name=f"Club-{uuid4().hex[:8]}")
        ladder = make_ladder(sport.id, club.id, name=f"Ladder-{uuid4().hex[:8]}")

        admin_user, normal_user = _create_user("Admin", is_admin=True), _create_user("Normal")
        make_member(admin_user.id, club.id, is_admin=True, elo=1200)
        make_member(normal_user.id, club.id, is_admin=False, elo=1100)

        a1, a2 = _create_user("A1"), _create_user("A2")
        ma1 = make_member(a1.id, club.id, elo=1000)
        ma2 = make_member(a2.id, club.id, elo=1010)
        team_a = make_team(ladder.id, name=f"Team A {uuid4().hex[:6]}")
        make_team_member(team_a.id, ma1.id)
        make_team_member(team_a.id, ma2.id)

        b1, b2 = _create_user("B1"), _create_user("B2")
        mb1 = make_member(b1.id, club.id, elo=1005)
        mb2 = make_member(b2.id, club.id, elo=995)
        team_b = make_team(ladder.id, name=f"Team B {uuid4().hex[:6]}")
        make_team_member(team_b.id, mb1.id)
        make_team_member(team_b.id, mb2.id)

        c1, c2 = _create_user("C1"), _create_user("C2")
        mc1 = make_member(c1.id, club.id, elo=1400)
        mc2 = make_member(c2.id, club.id, elo=1410)
        team_c = make_team(ladder.id, name=f"Team C {uuid4().hex[:6]}")
        make_team_member(team_c.id, mc1.id)
        make_team_member(team_c.id, mc2.id)

        today_date = date.today()
        d1, d2 = today_date + timedelta(days=1), today_date + timedelta(days=2)

        _add_availability(a1.id, d1, d2)
        _add_availability(a2.id, d1)
        _add_availability(b1.id, d1)
        _add_availability(b2.id, d1, d2)
        _add_availability(c1.id, d1)
        _add_availability(c2.id, d1)

        db.session.commit()

        return {
            "ladder_id": ladder.id,
            "admin_email": admin_user.email,
            "normal_email": normal_user.email,
            "a1_user_id": a1.id,
            "a2_user_id": a2.id,
            "team_a_id": team_a.id,
            "team_b_id": team_b.id,
            "team_c_id": team_c.id,
            "date_d1": d1,
        }

def future_played_at(days: int = 30):
    return (datetime.now() + timedelta(days=days)).replace(microsecond=0).isoformat()

def admin_login(client, app):
    email = "admin2@gmail.com"
    password = "adminpass"

    with app.app_context():
        admin = User(
            first_name="Admin",
            last_name="User",
            email=email,
            password=generate_password_hash(password),
            date_of_birth=date(1980, 1, 1),
            created_at=date.today(),
            is_admin=True,
            is_verified=True,
        )
        db.session.add(admin)
        db.session.commit()

    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200

    return {"Authorization": f"Bearer {res.get_json()['token']}"}

def create_friendly_calendar_data(app):
    with app.app_context():
        feed_token = "public-feed-token"

        user = make_user(email="calendar.user@gmail.com", feed_token=feed_token)
        sport = make_sport(name="Tennis", team_size=1)

        match = FriendlyMatch(
            sport_id=sport.id,
            created_by=user.id,
            played_at=datetime.now() + timedelta(days=30),
            duration_minutes=90,
            status="accepted"
        )
        db.session.add(match)
        db.session.flush()

        player = FriendlyMatchPlayer(
            friendly_match_id=match.id,
            user_id=user.id,
            side="A",
            response_status="accepted"
        )
        db.session.add(player)
        db.session.commit()

        user_auth = {
            "id": user.id,
            "email": user.email,
            "first_name": user.first_name,
            "is_admin": user.is_admin
        }

        return user_auth, feed_token
