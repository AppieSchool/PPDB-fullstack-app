from db import TeamEvent, db, Team, TeamMember, Member, Sport, Ladder, User
from flask import g
from datetime import date
from utils import get_member_for_user, get_team_member_rows, summarize_team_members, check_ladder_restrictions


def show_teams():
    """
    Gets all teams with the number of members per team.

    Returns:
        dict: A dictionary containing success status and a list of teams with their details.
    """
    teams_query = db.session.query(
        Team.id,
        Team.name,
        Team.ladder_id,
        db.func.count(TeamMember.id).label("member_count")
    ).outerjoin(TeamMember, TeamMember.team_id == Team.id).group_by(Team.id).order_by(Team.id)

    teams = []
    for t in teams_query:
        ladder = db.session.get(Ladder, t.ladder_id)
        ladder_name = ladder.name if ladder else "Unknown"
        members_q = get_team_member_rows(t.id)
        member_names, _ = summarize_team_members(members_q)
        sport = db.session.get(Sport, ladder.sport_id)
        teams.append({
            "team_id": t.id,
            "team_name": t.name,
            "member_count": t.member_count,
            "members": member_names,
            "ladder_name": ladder.name if ladder else "Unknown",
            "team_size": sport.team_size if sport else 1
        })

    return {"success": True, "teams": teams}


def create_team(team_name, user_id, ladder_id):
    """
    Creates a new team and adds the creator as the first member.
    The user must be in a club and not already in a team for the specified ladder.

    Args:
        team_name (str): The name of the new team.
        user_id (int): The ID of the user creating the team.
        ladder_id (int): The ID of the ladder the team will belong to.

    Returns:
        dict: A dictionary containing success status and team ID or error message.
    """
    user_id = int(user_id)

    # In a club?
    member = get_member_for_user(user_id)
    if not member or not member.club_id:
        return {"success": False, "error": "not_in_club"}

    ladder = db.session.get(Ladder, ladder_id)
    if not ladder:
        return {"success": False, "error": "ladder_not_found"}

    in_team_this_ladder = (
        db.session.query(TeamMember)
        .join(Team, Team.id == TeamMember.team_id)
        .filter(TeamMember.member_id == member.id, Team.ladder_id == ladder_id)
        .first()
    )
    if in_team_this_ladder:
        return {"success": False, "error": "already_in_team_in_this_ladder"}

    # Single source of truth for ladder eligibility – gender + age checks.
    user = db.session.get(User, user_id)
    restriction_error = check_ladder_restrictions(user, ladder)
    if restriction_error:
        return {"success": False, **restriction_error}

    # Create new team
    new_team = Team(
        name=team_name,
        ladder_id=ladder.id,
        created_at=date.today()
    )
    db.session.add(new_team)
    db.session.commit()

    # Add creator as member
    team_member = TeamMember(
        team_id=new_team.id,
        member_id=member.id
    )
    db.session.add(team_member)
    db.session.commit()

    return {"success": True, "message": "team_created", "team_id": new_team.id}


def join_team(team_id):
    """
    Adds the current user to an existing team.
    The user must be in a club and not already in a team for that ladder.
    The team must not be full.

    Args:
        team_id (int): The ID of the team to join.

    Returns:
        dict: A dictionary containing success status and message or error message.
    """
    user_id = int(g.current_user['sub'])

    # Must be in a club
    member = get_member_for_user(user_id)
    if not member or not member.club_id:
        return {"success": False, "error": "not_in_club"}

    # Check if the team exists
    team = db.session.query(Team).filter_by(id=team_id).first()
    if not team:
        return {"success": False, "error": "team_not_found"}

    # Check if user is already in this ladder
    in_team_this_ladder = (
        db.session.query(TeamMember)
        .join(Team, Team.id == TeamMember.team_id)
        .filter(TeamMember.member_id == member.id, Team.ladder_id == team.ladder_id)
        .first()
    )
    if in_team_this_ladder:
        return {"success": False, "error": "already_in_team_in_this_ladder"}

    # Single source of truth for ladder eligibility – gender + age checks.
    ladder = db.session.get(Ladder, team.ladder_id)
    user = db.session.get(User, user_id)
    restriction_error = check_ladder_restrictions(user, ladder)
    if restriction_error:
        return {"success": False, **restriction_error}

    # Check if team is not full
    members_count = db.session.query(TeamMember).filter_by(team_id=team_id).count()
    if members_count >= 2:
        return {"success": False, "error": "team_full"}

    # Add member
    new_member = TeamMember(
        team_id=team_id,
        member_id=member.id
    )
    db.session.add(new_member)
    # notify the existing teammate if present
    existing = db.session.query(TeamMember).filter(
        TeamMember.team_id == team_id,
        TeamMember.member_id != member.id
    ).first()
    if existing:
        teammate = db.session.query(Member).filter_by(id=existing.member_id).first()
        if teammate:
            db.session.add(TeamEvent(
                team_id=team_id,
                actor_id=user_id,
                target_id=teammate.user_id,
                action='joined'
            ))

    db.session.commit()
    return {"success": True, "message": "joined_team"}


def leave_team(team_id):
    """
    Removes the current user from a team.
    If the team becomes empty, the team is automatically deleted.

    Args:
        team_id (int): The ID of the team to leave.

    Returns:
        dict: A dictionary containing success status and message or error message.
    """
    user_id = int(g.current_user['sub'])
    member = get_member_for_user(user_id)
    if not member:
        return {"success": False, "error": "not_in_club"}

    tm = db.session.query(TeamMember).filter_by(team_id=team_id, member_id=member.id).first()
    if not tm:
        return {"success": False, "error": "not_in_team"}

    db.session.delete(tm)
    db.session.flush()

    remaining = db.session.query(TeamMember).filter_by(team_id=team_id).count()
    if remaining == 0:
        team = db.session.get(Team, team_id)
        if team:
            db.session.delete(team)

    db.session.commit()
    return {"success": True, "message": "left_team"}


def search_players(query, team_id):
    """
    Searches for players in the same club as the team who are not already in a team for that ladder.
    Used for inviting players to a team.

    Args:
        query (str): The search query (name or email).
        team_id (int): The ID of the team searching for players.

    Returns:
        dict: A dictionary containing success status and a list of found players.
    """
    team = db.session.get(Team, team_id)
    if not team:
        return {"success": False, "error": "team_not_found"}

    ladder = db.session.get(Ladder, team.ladder_id)
    if not ladder:
        return {"success": False, "error": "ladder_not_found"}

    club_id = ladder.club_id
    if not club_id:
        return {"success": False, "error": "club_not_found"}

    # Subquery to find all member IDs already in a team for this ladder
    subq = db.session.query(TeamMember.member_id).join(Team, Team.id == TeamMember.team_id).filter(Team.ladder_id == ladder.id).subquery()

    # Query users in the same club who are not in the subquery
    users_q = db.session.query(User).join(Member, Member.user_id == User.id).filter(
        Member.club_id == club_id,
        ~Member.id.in_(subq)
    )

    if query:
        users_q = users_q.filter(
            (User.first_name.ilike(f"%{query}%")) |
            (User.last_name.ilike(f"%{query}%")) |
            (User.email.ilike(f"%{query}%"))
        )

    users = users_q.limit(10).all()
    result = []
    for u in users:
        result.append({
            "id": u.id,
            "first_name": u.first_name,
            "last_name": u.last_name,
            "email": u.email
        })

    # Frontend expects "users" key
    return {"success": True, "users": result}


def invite_player(team_id, player_user_id):
    """
    Creates a pending invitation for a player to join a team.
    The player must be in the same club and not already in a team for the ladder.
    The team must not be full.

    Args:
        team_id (int): The ID of the team.
        player_user_id (int): The user ID of the player to invite.

    Returns:
        dict: A dictionary containing success status and message or error message.
    """
    team = db.session.get(Team, team_id)
    if not team:
        return {"success": False, "error": "team_not_found"}

    # Ladder and sport check
    ladder = db.session.get(Ladder, team.ladder_id)
    sport = db.session.get(Sport, ladder.sport_id)
    if sport.team_size <= 1:
        return {"success": False, "error": "solo_ladder"}

    # Check if team is full (max 2)
    count = db.session.query(TeamMember).filter_by(team_id=team_id).count()
    if count >= 2:
        return {"success": False, "error": "team_full"}

    # Player must be in the same club
    member = db.session.query(Member).filter_by(user_id=player_user_id, club_id=ladder.club_id).first()
    if not member:
        return {"success": False, "error": "player_not_in_club"}

    # Already in a team for this ladder?
    existing = db.session.query(TeamMember).join(Team).filter(
        TeamMember.member_id == member.id,
        Team.ladder_id == ladder.id
    ).first()
    if existing:
        return {"success": False, "error": "player_already_in_ladder"}

    # Already invited?
    existing_invite = db.session.query(TeamEvent).filter_by(
        team_id=team_id,
        target_id=player_user_id,
        action='invite',
        status='pending'
    ).first()
    if existing_invite:
        return {"success": False, "error": "player_already_invited"}

    # Add invitation event
    actor_id = int(g.current_user['sub'])
    db.session.add(TeamEvent(
        team_id=team_id,
        actor_id=actor_id,
        target_id=player_user_id,
        action='invite',
        status='pending'
    ))
    
    db.session.commit()

    return {"success": True, "message": "player_invited"}


def respond_to_invite(event_id, action):
    """
    Handles a user's response to a team invitation.

    Args:
        event_id (int): The ID of the TeamEvent representing the invitation.
        action (str): The response action ('accept' or 'reject').

    Returns:
        dict: A dictionary containing success status and message or error message.
    """
    user_id = int(g.current_user['sub'])
    event = db.session.get(TeamEvent, event_id)

    if not event or event.target_id != user_id or event.action != 'invite' or event.status != 'pending':
        return {"success": False, "error": "invalid_invitation"}

    if action == 'reject':
        event.status = 'rejected'
        event.read = True
        event.notification_dismissed = True
        db.session.commit()
        return {"success": True, "message": "invite_rejected"}

    if action == 'accept':
        team = db.session.get(Team, event.team_id)
        if not team:
            return {"success": False, "error": "team_not_found"}

        # Team full check
        count = db.session.query(TeamMember).filter_by(team_id=team.id).count()
        if count >= 2:
            return {"success": False, "error": "team_full"}

        # Member eligibility
        member = get_member_for_user(user_id)
        if not member:
            return {"success": False, "error": "not_in_club"}

        # Already in a team for this ladder?
        existing = db.session.query(TeamMember).join(Team).filter(
            TeamMember.member_id == member.id,
            Team.ladder_id == team.ladder_id
        ).first()
        if existing:
            return {"success": False, "error": "already_in_team_in_this_ladder"}

        # Restriction check
        ladder = db.session.get(Ladder, team.ladder_id)
        user = db.session.get(User, user_id)
        restriction_error = check_ladder_restrictions(user, ladder)
        if restriction_error:
            return {"success": False, **restriction_error}

        # Success: Add to team
        tm = TeamMember(team_id=team.id, member_id=member.id)
        db.session.add(tm)
        event.status = 'accepted'
        event.read = True
        event.notification_dismissed = True

        # Notify the inviter
        db.session.add(TeamEvent(
            team_id=team.id,
            actor_id=user_id,
            target_id=event.actor_id,
            action='joined'
        ))

        db.session.commit()
        return {"success": True, "message": "invite_accepted"}

    return {"success": False, "error": "invalid_action"}
