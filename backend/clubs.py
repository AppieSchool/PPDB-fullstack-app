from db import Availability, JoinRequest, Ladder, Match, Request, Sport, Team, TeamMember, db, User, ClubRequest, Club, Member, TeamEvent, Score, MatchReminder
from flask import g
from datetime import date, timedelta
from flask_mail import Message
from utils import get_member_for_user


def request_new_club(club_name: str, city: str, motivation: str, attachments: list, mail_instance):
    """
    Submits a new club request and notifies all site administrators via email.

    Args:
        club_name (str): The name of the proposed club.
        city (str): The city where the club is located.
        motivation (str): The requester's motivation.
        attachments (list): A list of dictionaries containing filename, mimetype, and base64 data.
        mail_instance (Mail): The Flask-Mail instance.

    Returns:
        dict: A dictionary with success status and request ID or error message.
    """
    import json, base64 as b64mod

    user_id = int(g.current_user['sub'])
    user = db.session.get(User, user_id)
    if not user:
        return {"success": False, "error": "user_not_found"}

    # Only one pending club request allowed per user at a time
    existing_pending = db.session.query(ClubRequest).filter_by(
        user_id=user_id, status='pending'
    ).first()
    if existing_pending:
        return {"success": False, "error": "pending_request_exists"}

    club_req = ClubRequest(
        user_id=user_id,
        club_name=club_name,
        city=city,
        motivation=motivation or "",
        status='pending',
        created_at=date.today(),
        attachments=json.dumps(attachments) if attachments else None,
    )
    db.session.add(club_req)
    db.session.commit()

    admins = db.session.query(User).filter_by(is_admin=True).all()
    admin_emails = [a.email for a in admins]

    if admin_emails:
        from config import config_data as config
        msg = Message(
            subject=f"[MatchUp] New club request: {club_name} / Nieuwe club-aanvraag: {club_name}",
            sender=config['mail_sender'],
            recipients=admin_emails
        )
        msg.body = f"""Hallo Admin,

{user.first_name} {user.last_name} ({user.email}) heeft een aanvraag ingediend om een nieuwe club aan te maken.

Details van de aanvraag (ID #{club_req.id}):
  • Clubnaam  : {club_name}
  • Stad      : {city}
  • Motivatie : {motivation or '(geen motivatie opgegeven)'}
  • Bijlagen  : {len(attachments)} bestand(en)
  • Aangevraagd op: {date.today().isoformat()}

Gelieve deze aanvraag te beoordelen via het admin-paneel.

---

Hello Admin,

{user.first_name} {user.last_name} ({user.email}) has submitted a request to create a new club.

Request details (ID #{club_req.id}):
  • Club name  : {club_name}
  • City       : {city}
  • Motivation : {motivation or '(no motivation provided)'}
  • Attachments: {len(attachments)} file(s)
  • Requested on: {date.today().isoformat()}

Please review this request via the admin panel.

— The MatchUp system
"""
        for att in attachments:
            try:
                file_bytes = b64mod.b64decode(att["data_b64"])
                msg.attach(att["filename"], att["mimetype"], file_bytes)
            except Exception:
                pass

        mail_instance.send(msg)

    return {"success": True, "message": "club_request_submitted", "request_id": club_req.id}


def review_club_request(request_id: int, action: str, mail_instance):
    """
    Reviews a club creation request (approve/reject) and notifies the requester.
    On approval, the club and an initial administrative membership are created.

    Args:
        request_id (int): The ID of the club request.
        action (str): The review action ('approve' or 'reject').
        mail_instance (Mail): The Flask-Mail instance.

    Returns:
        dict: A dictionary with success status and action taken or error message.
    """
    from config import config_data as config

    club_req = db.session.get(ClubRequest, request_id)
    if not club_req:
        return {"success": False, "error": "request_not_found"}
    if club_req.status != 'pending':
        return {"success": False, "error": "request_already_reviewed"}

    user = db.session.get(User, club_req.user_id)
    if not user:
        return {"success": False, "error": "user_not_found"}

    if action == "approve":
        new_club = Club(name=club_req.club_name, city=club_req.city, created_at=date.today())
        db.session.add(new_club)
        db.session.flush()

        existing_member = db.session.query(Member).filter_by(user_id=user.id).first()
        if not existing_member:
            member = Member(user_id=user.id, club_id=new_club.id, joined_at=date.today(), is_admin=True)
            db.session.add(member)
        else:
            existing_member.club_id = new_club.id
            existing_member.is_admin = True

        club_req.status = 'approved'
        db.session.commit()

        msg = Message(
            subject="[MatchUp] Your club request has been approved! / Je club-aanvraag is goedgekeurd!",
            sender=config['mail_sender'],
            recipients=[user.email]
        )
        msg.body = f"""Hallo {user.first_name},

Goed nieuws! Je aanvraag om de club "{club_req.club_name}" in {club_req.city} aan te maken is goedgekeurd.
Je bent automatisch toegevoegd als lid en clubbeheerder.

Veel plezier bij MatchUp!

---

Hello {user.first_name},

Good news! Your request to create the club "{club_req.club_name}" in {club_req.city} has been approved.
You have been automatically added as a member and club administrator.

Have fun with MatchUp!

— The MatchUp Team
"""
        mail_instance.send(msg)

    else:  # reject
        club_req.status = 'rejected'
        db.session.commit()

        msg = Message(
            subject="[MatchUp] Your club request was not approved / Je club-aanvraag werd niet goedgekeurd",
            sender=config['mail_sender'],
            recipients=[user.email]
        )
        msg.body = f"""Hallo {user.first_name},

Helaas is je aanvraag om de club "{club_req.club_name}" aan te maken niet goedgekeurd door een admin.

Heb je vragen? Neem contact op met ons via {config['mail_sender']}.

---

Hello {user.first_name},

Unfortunately, your request to create the club "{club_req.club_name}" was not approved by an admin.

Do you have questions? Contact us via {config['mail_sender']}.

— The MatchUp Team
"""
        mail_instance.send(msg)

    return {"success": True, "action": action}


def show_clubs():
    """
    Lists all clubs and identifies the current user's membership and request status.

    Returns:
        dict: A dictionary with success status, list of clubs, and user's current club ID.
    """
    user_id = int(g.current_user["sub"])
    clubs = db.session.query(Club).all()
    clubs_list = []

    # Single query for user's club membership
    member = get_member_for_user(user_id)
    member_club_id = member.club_id if member else None

    # Single query for all pending join requests for this user
    pending_club_ids = {
        r.club_id
        for r in db.session.query(JoinRequest.club_id).filter_by(
            user_id=user_id, status='pending'
        ).all()
    }

    for c in clubs:
        ladders = db.session.query(Ladder).filter_by(club_id=c.id).all()
        sports = [db.session.query(Sport).get(l.sport_id).name for l in ladders]

        if c.id == member_club_id:
            status = "member"
        elif c.id in pending_club_ids:
            status = "pending"
        else:
            status = "none"

        clubs_list.append({
            "id": c.id,
            "name": c.name,
            "city": c.city,
            "sports": sports,
            "request_status": status,
            "has_pending_request": c.id in pending_club_ids,
        })

    return {
        "success": True,
        "clubs": clubs_list,
        "user_club": member_club_id,
    }


def request_join(club_id):
    """
    Creates a simple join request for a club (legacy system).

    Args:
        club_id (int): The ID of the club to join.

    Returns:
        dict: A dictionary with success status or error message.
    """
    user_id = int(g.current_user["sub"])

    club = db.session.query(Club).filter_by(id=club_id).first()
    if not club:
        return {"success": False, "error": "club_not_found"}

    existing_membership = db.session.query(Member).filter_by(
        user_id=user_id, club_id=club_id
    ).first()
    if existing_membership:
        return {"success": False, "error": "already_in_club"}

    existing_request = db.session.query(Request).filter_by(
        user_id=user_id, club_id=club_id
    ).first()
    if existing_request:
        return {"success": False, "error": "request_already_exists"}

    new_request = Request(
        user_id=user_id,
        club_id=club_id,
        expires_at=date.today() + timedelta(days=14)
    )
    db.session.add(new_request)
    db.session.commit()

    return {"success": True, "message": "join_request_created"}


def request_join_club(club_id: int, motivation: str, mail_instance):
    """
    Submits a formal request to join a club and notifies club administrators via email.

    Args:
        club_id (int): The ID of the club.
        motivation (str): The requester's motivation.
        mail_instance (Mail): The Flask-Mail instance.

    Returns:
        dict: A dictionary with success status or error message.
    """
    from config import config_data as config

    user_id = int(g.current_user['sub'])
    user = db.session.get(User, user_id)
    if not user:
        return {"success": False, "error": "user_not_found"}

    club = db.session.get(Club, club_id)
    if not club:
        return {"success": False, "error": "club_not_found"}

    existing_member = db.session.query(Member).filter_by(user_id=user_id, club_id=club_id).first()
    if existing_member:
        return {"success": False, "error": "already_member"}

    existing_req = db.session.query(JoinRequest).filter_by(
        user_id=user_id, club_id=club_id
    ).first()
    if existing_req:
        if existing_req.status == 'pending':
            return {"success": False, "error": "request_already_pending"}
        # Previous request was approved or rejected — reuse the row to avoid
        # UniqueViolation on uq_join_request_user_club
        existing_req.motivation = motivation or ""
        existing_req.status = 'pending'
        existing_req.created_at = date.today()
        existing_req.seen = False
        db.session.commit()
    else:
        join_req = JoinRequest(
            user_id=user_id,
            club_id=club_id,
            motivation=motivation or "",
            status='pending',
            created_at=date.today(),
        )
        db.session.add(join_req)
        db.session.commit()

    club_admins = db.session.query(User).join(
        Member, Member.user_id == User.id
    ).filter(Member.club_id == club_id, Member.is_admin == True).all()

    admin_emails = [a.email for a in club_admins]
    if admin_emails:
        msg = Message(
            subject=f"[MatchUp] New member request for {club.name} / Nieuwe lid-aanvraag voor {club.name}",
            sender=config['mail_sender'],
            recipients=admin_emails,
        )
        msg.body = f"""Hallo Club Admin,

{user.first_name} {user.last_name} ({user.email}) wil lid worden van jouw club "{club.name}".

Motivatie: {motivation or '(geen motivatie opgegeven)'}

Bekijk en beoordeel de aanvraag via het 'My Club' paneel op MatchUp.

---

Hello Club Admin,

{user.first_name} {user.last_name} ({user.email}) wants to join your club "{club.name}".

Motivation: {motivation or '(no motivation provided)'}

Review the request via the 'My Club' panel on MatchUp.

— The MatchUp system
"""
        mail_instance.send(msg)

    return {"success": True, "message": "join_request_submitted"}


def review_join_request(join_request_id: int, action: str, mail_instance):
    """
    Processes a club membership join request (approve/reject) and notifies the user.

    Args:
        join_request_id (int): The ID of the join request.
        action (str): The review action ('approve' or 'reject').
        mail_instance (Mail): The Flask-Mail instance.

    Returns:
        dict: A dictionary with success status or error message.
    """
    from config import config_data as config

    user_id = int(g.current_user['sub'])

    join_req = db.session.get(JoinRequest, join_request_id)
    if not join_req:
        return {"success": False, "error": "request_not_found"}

    admin_member = db.session.query(Member).filter_by(
        user_id=user_id, club_id=join_req.club_id, is_admin=True
    ).first()
    if not admin_member:
        return {"success": False, "error": "forbidden"}

    if join_req.status != 'pending':
        return {"success": False, "error": "request_already_reviewed"}

    requester = db.session.get(User, join_req.user_id)
    club = db.session.get(Club, join_req.club_id)

    if action == "approve":
        existing = db.session.query(Member).filter_by(user_id=join_req.user_id).first()
        if not existing:
            new_member = Member(
                user_id=join_req.user_id,
                club_id=join_req.club_id,
                joined_at=date.today(),
                is_admin=False,
            )
            db.session.add(new_member)
        else:
            existing.club_id = join_req.club_id
            existing.is_admin = False

        join_req.status = 'approved'
        db.session.commit()

        if requester:
            msg = Message(
                subject=f"[MatchUp] You have been admitted to {club.name}! / Je bent toegelaten tot {club.name}!",
                sender=config['mail_sender'],
                recipients=[requester.email],
            )
            msg.body = f"""Hallo {requester.first_name},

Goed nieuws! De club admin van "{club.name}" heeft je aanvraag goedgekeurd.
Je bent nu officieel lid van de club.

Veel plezier bij MatchUp!

---

Hello {requester.first_name},

Good news! The club admin of "{club.name}" has approved your request.
You are now officially a member of the club.

Have fun with MatchUp!

— The MatchUp Team
"""
            mail_instance.send(msg)

    else:  # reject
        join_req.status = 'rejected'
        db.session.commit()

        if requester:
            msg = Message(
                subject=f"[MatchUp] Your request for {club.name} was rejected / Je aanvraag voor {club.name} werd afgewezen",
                sender=config['mail_sender'],
                recipients=[requester.email],
            )
            msg.body = f"""Hallo {requester.first_name},

Helaas heeft de club admin van "{club.name}" je aanvraag niet goedgekeurd.

Heb je vragen? Neem contact op via {config['mail_sender']}.

---

Hello {requester.first_name},

Unfortunately, the club admin of "{club.name}" has not approved your request.

Do you have questions? Contact us via {config['mail_sender']}.

— The MatchUp Team
"""
            mail_instance.send(msg)

    return {"success": True, "action": action}


def join_club(club_id):
    """
    Add the current user directly to a club.
    """
    user_id = int(g.current_user['sub'])

    club = db.session.query(Club).filter_by(id=club_id).first()
    if not club:
        return {"success": False, "error": "club_not_found"}

    member = get_member_for_user(user_id)
    if member and member.club_id is not None:
        return {"success": False, "error": "already_in_club"}

    if not member:
        member = Member(user_id=user_id, club_id=club_id, joined_at=date.today())
        db.session.add(member)
    else:
        member.club_id = club_id
        member.joined_at = date.today()

    db.session.commit()
    return {"success": True, "message": "joined_club"}


def leave_club(club_id):
    """
    Let the current user leave a club.
    If the club is then empty, it is automatically removed.
    """
    user_id = int(g.current_user["sub"])

    member = db.session.query(Member).filter_by(user_id=user_id, club_id=club_id).first()
    if not member:
        return {"success": False, "error": "not_a_member"}

    db.session.delete(member)
    db.session.flush()

    # Clean up this user's JoinRequest so they can re-apply later without hitting
    # the unique constraint on (user_id, club_id)
    old_req = db.session.query(JoinRequest).filter_by(
        user_id=user_id, club_id=club_id
    ).first()
    if old_req:
        db.session.delete(old_req)
        db.session.flush()

    # Auto-delete club if no members remain (cascade handles all other FK references)
    remaining = db.session.query(Member).filter_by(club_id=club_id).count()
    if remaining == 0:
        _delete_club_cascade(club_id)

    db.session.commit()
    return {"success": True, "message": "left_club"}


def _delete_club_cascade(club_id: int):
    """
    Delete all rows that reference this club, then delete the club itself.
    Strictly ordered to avoid ForeignKeyViolations.
    """
    with db.session.no_autoflush:
        # 1. Get IDs for ladders and teams
        ladders = db.session.query(Ladder).filter_by(club_id=club_id).all()
        ladder_ids = [l.id for l in ladders]
        
        if ladder_ids:
            teams = db.session.query(Team).filter(Team.ladder_id.in_(ladder_ids)).all()
            team_ids = [t.id for t in teams]
            
            if team_ids:
                # 2. Matches and their children
                matches = db.session.query(Match).filter(
                    (Match.home_team_id.in_(team_ids)) | (Match.away_team_id.in_(team_ids))
                ).all()
                match_ids = [m.id for m in matches]
                
                if match_ids:
                    db.session.query(Score).filter(Score.match_id.in_(match_ids)).delete(synchronize_session=False)
                    db.session.query(MatchReminder).filter(MatchReminder.match_id.in_(match_ids)).delete(synchronize_session=False)
                    db.session.query(Match).filter(Match.id.in_(match_ids)).delete(synchronize_session=False)
                
                # 3. Team children
                db.session.query(TeamMember).filter(TeamMember.team_id.in_(team_ids)).delete(synchronize_session=False)
                db.session.query(TeamEvent).filter(TeamEvent.team_id.in_(team_ids)).delete(synchronize_session=False)
                
                # 4. Teams
                db.session.query(Team).filter(Team.id.in_(team_ids)).delete(synchronize_session=False)
            
            # 5. Ladders
            db.session.query(Ladder).filter(Ladder.id.in_(ladder_ids)).delete(synchronize_session=False)

        # 6. Club direct children
        db.session.query(JoinRequest).filter_by(club_id=club_id).delete(synchronize_session=False)
        db.session.query(Request).filter_by(club_id=club_id).delete(synchronize_session=False)
        db.session.query(Member).filter_by(club_id=club_id).delete(synchronize_session=False)
        
        # 7. The Club itself
        db.session.query(Club).filter_by(id=club_id).delete(synchronize_session=False)


def _auto_delete_if_no_admin(club_id: int):
    """
    Delete the club if it has no admin members left.
    Called after a user (who was club admin) gets deleted.
    Does NOT commit — caller is responsible.
    """
    has_admin = db.session.query(Member).filter_by(
        club_id=club_id, is_admin=True
    ).first()
    if not has_admin:
        _delete_club_cascade(club_id)


def delete_club(club_id: int, requesting_user_id: int, is_site_admin: bool):
    """
    Delete a club. Allowed for the club admin or a site admin.
    """
    club = db.session.get(Club, club_id)
    if not club:
        return {"success": False, "error": "club_not_found"}

    if not is_site_admin:
        admin_member = db.session.query(Member).filter_by(
            user_id=requesting_user_id, club_id=club_id, is_admin=True
        ).first()
        if not admin_member:
            return {"success": False, "error": "forbidden"}

    try:
        _delete_club_cascade(club_id)
        db.session.commit()
        return {"success": True, "message": "club_deleted"}
    except Exception as e:
        db.session.rollback()
        return {"success": False, "error": str(e)}


def kick_member(club_id, user_id):
    """
    Removes a member from the club.
    Only allowed for club administrators or site administrators.
    The last administrator cannot be kicked (club would become orphan).

    Args:
        club_id (int): The ID of the club.
        user_id (int): The user ID of the member to kick.

    Returns:
        dict: A dictionary containing success status and message or error message.
    """
    member = db.session.query(Member).filter_by(club_id=club_id, user_id=user_id).first()
    if not member:
        return {"success": False, "error": "member_not_found"}

    if member.is_admin:
        admin_count = db.session.query(Member).filter_by(club_id=club_id, is_admin=True).count()
        if admin_count <= 1:
            return {"success": False, "error": "cannot_kick_last_admin"}

    # Remove from teams in this club first
    ladders = db.session.query(Ladder).filter_by(club_id=club_id).all()
    ladder_ids = [l.id for l in ladders]

    if ladder_ids:
        team_members = db.session.query(TeamMember).join(Team).filter(
            TeamMember.member_id == member.id,
            Team.ladder_id.in_(ladder_ids)
        ).all()
        for tm in team_members:
            team_id = tm.team_id
            db.session.delete(tm)
            db.session.flush()
            remaining = db.session.query(TeamMember).filter_by(team_id=team_id).count()
            if remaining == 0:
                team = db.session.get(Team, team_id)
                if team:
                    db.session.delete(team)

    db.session.delete(member)
    db.session.commit()
    return {"success": True, "message": "member_kicked"}


def promote_member(club_id, user_id):
    """
    Promotes a club member to administrator status.

    Args:
        club_id (int): The ID of the club.
        user_id (int): The user ID of the member to promote.

    Returns:
        dict: A dictionary containing success status and message or error message.
    """
    member = db.session.query(Member).filter_by(club_id=club_id, user_id=user_id).first()
    if not member:
        return {"success": False, "error": "member_not_found"}

    if member.is_admin:
        return {"success": True, "message": "already_admin"}

    member.is_admin = True
    db.session.commit()
    return {"success": True, "message": "member_promoted"}


def delete_ladder(ladder_id: int):
    """
    Deletes a specific ladder and all its associated teams, team members, and matches.

    Args:
        ladder_id (int): The ID of the ladder.

    Returns:
        dict: A dictionary containing success status and message or error message.
    """
    ladder = db.session.get(Ladder, ladder_id)
    if not ladder:
        return {"success": False, "error": "ladder_not_found"}

    try:
        _delete_ladder_cascade(ladder_id)
        db.session.commit()
        return {"success": True, "message": "ladder_deleted"}
    except Exception as e:
        db.session.rollback()
        return {"success": False, "error": str(e)}


def _delete_ladder_cascade(ladder_id: int):
    """
    Deletes all rows associated with a ladder in the correct order to satisfy FK constraints.
    Does NOT commit — caller is responsible.
    """
    with db.session.no_autoflush:
        teams = db.session.query(Team).filter_by(ladder_id=ladder_id).all()
        team_ids = [t.id for t in teams]

        if team_ids:
            # 1. Matches and their children
            matches = db.session.query(Match).filter(
                (Match.home_team_id.in_(team_ids)) | (Match.away_team_id.in_(team_ids))
            ).all()
            match_ids = [m.id for m in matches]

            if match_ids:
                db.session.query(Score).filter(Score.match_id.in_(match_ids)).delete(synchronize_session=False)
                db.session.query(MatchReminder).filter(MatchReminder.match_id.in_(match_ids)).delete(synchronize_session=False)
                db.session.query(Match).filter(Match.id.in_(match_ids)).delete(synchronize_session=False)

            # 2. Team children
            db.session.query(TeamMember).filter(TeamMember.team_id.in_(team_ids)).delete(synchronize_session=False)
            db.session.query(TeamEvent).filter(TeamEvent.team_id.in_(team_ids)).delete(synchronize_session=False)

            # 3. Teams
            db.session.query(Team).filter(Team.id.in_(team_ids)).delete(synchronize_session=False)

        # 4. The ladder itself
        db.session.query(Ladder).filter_by(id=ladder_id).delete(synchronize_session=False)
