from flask import Blueprint, jsonify, g
from sqlalchemy import and_, or_
from db import (
    db, Member, JoinRequest, User, Club, TeamEvent, Team, Match,
    FriendlyMatch, FriendlyMatchPlayer, Sport, ClubRequest,
)
from auth import token_required

notifications_bp = Blueprint('notifications', __name__)

@notifications_bp.route("", methods=["GET"])
@token_required
def get_notifications():
    """
    Fetches pending notifications for the current user.
    Includes join requests for club admins and team events (joins, leaves, match confirmations).

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON response with a list of notifications.
    """
    user_id = int(g.current_user["sub"])
    result = []

    if g.current_user.get("is_admin"):
        pending_club_requests = db.session.query(ClubRequest, User).join(
            User, User.id == ClubRequest.user_id
        ).filter(
            ClubRequest.status == "pending",
            ClubRequest.seen == False,
        ).all()

        for req, user in pending_club_requests:
            result.append({
                "id": req.id,
                "type": "club_request",
                "message": (
                    f"{user.first_name} {user.last_name} requested to create "
                    f"{req.club_name}"
                ),
            })

    # club admin: pending join requests
    admin_memberships = db.session.query(Member).filter_by(
        user_id=user_id, is_admin=True
    ).all()

    if admin_memberships:
        admin_club_ids = [m.club_id for m in admin_memberships]
        pending_requests = db.session.query(JoinRequest, User, Club).join(
            User, User.id == JoinRequest.user_id
        ).join(
            Club, Club.id == JoinRequest.club_id
        ).filter(
            JoinRequest.club_id.in_(admin_club_ids),
            JoinRequest.status == 'pending',
            JoinRequest.seen == False
        ).all()

        for req, user, club in pending_requests:
            result.append({
                "id": req.id,
                "type": "join_request",
                "message": f"{user.first_name} {user.last_name} wants to join {club.name}",
            })

    # team events: unread events, including pending invites
    events = db.session.query(TeamEvent, User, Team).join(
        User, User.id == TeamEvent.actor_id
    ).join(
        Team, Team.id == TeamEvent.team_id
    ).filter(
        TeamEvent.target_id == user_id,
        or_(
            and_(
                TeamEvent.action == "invite",
                TeamEvent.status == "pending",
                TeamEvent.notification_dismissed == False,
            ),
            and_(
                TeamEvent.action != "invite",
                TeamEvent.read == False,
            ),
        ),
    ).all()

    for event, actor, team in events:
        event_type = "team_event"
        if event.action == "joined":
            msg = f"{actor.first_name} {actor.last_name} joined {team.name}"
        elif event.action == "invite" and event.status == "pending":
            event_type = "team_invite"
            msg = f"{actor.first_name} {actor.last_name} invited you to join {team.name}"
        elif event.action == "left":
            msg = f"{actor.first_name} {actor.last_name} left {team.name}"
        elif event.action == "match_confirmed":
            event_type = "match_confirmed"
            match = db.session.query(Match).filter(
                (Match.home_team_id == event.team_id) | (Match.away_team_id == event.team_id)
            ).filter(Match.status == "confirmed").order_by(Match.id.desc()).first()
            datum = match.date.strftime('%d/%m/%Y') if match else "?"
            msg = f"Your match on {datum} has been accepted by both teams!"
        elif event.action == "elo_decay_warning":
            event_type = "elo_warning"
            msg = "⚠️ Your ELO rating will start declining in 1 week if you don't play a match."
        elif event.action == "match_reminder":
            event_type = "match_reminder"
            match = db.session.query(Match).filter(
                (Match.home_team_id == event.team_id) | (Match.away_team_id == event.team_id)
            ).order_by(Match.id.desc()).first()
            date_label = match.date.strftime('%d/%m/%Y') if match else "?"
            msg = f"⏰ Reminder: you have a match on {date_label}!"
        else:
            msg = f"{actor.first_name} {actor.last_name}: {event.action}"

        result.append({
            "id": event.id,
            "type": event_type,
            "message": msg,
        })

    friendly_invites = db.session.query(
        FriendlyMatchPlayer, FriendlyMatch, User, Sport
    ).join(
        FriendlyMatch, FriendlyMatch.id == FriendlyMatchPlayer.friendly_match_id
    ).join(
        User, User.id == FriendlyMatch.created_by
    ).join(
        Sport, Sport.id == FriendlyMatch.sport_id
    ).filter(
        FriendlyMatchPlayer.user_id == user_id,
        FriendlyMatchPlayer.response_status == "pending",
        FriendlyMatchPlayer.notification_dismissed == False,
        FriendlyMatch.status == "pending",
    ).all()

    for player, friendly_match, creator, sport in friendly_invites:
        date_label = friendly_match.played_at.strftime("%d/%m/%Y") if friendly_match.played_at else "?"
        result.append({
            "id": player.id,
            "type": "friendly_match_invite",
            "message": (
                f"{creator.first_name} {creator.last_name} invited you "
                f"to a friendly {sport.name} match on {date_label}"
            ),
        })

    return jsonify(result), 200

@notifications_bp.patch("/read")
@token_required
def mark_notifications_read():
    """
    Marks all unread team event notifications for the user as read,
    except for pending invitations.

    HTTP Methods: PATCH
    Response Codes: 200 (OK)

    Returns:
        Response: JSON response with success status.
    """
    user_id = int(g.current_user["sub"])
    # Do not mark pending invites as read automatically
    db.session.query(TeamEvent).filter(
        TeamEvent.target_id == user_id,
        TeamEvent.read == False,
        ~((TeamEvent.action == 'invite') & (TeamEvent.status == 'pending'))
    ).update({"read": True}, synchronize_session=False)
    db.session.commit()
    return jsonify({"ok": True}), 200

@notifications_bp.delete("/<string:notification_type>/<int:notification_id>")
@token_required
def delete_notification(notification_type, notification_id):
    """
    Hides one notification for the current user.

    Join-request notifications are backed by pending JoinRequest rows, so
    deleting the notification only hides the alert. The request itself remains
    pending and can still be handled from the club/admin flow.
    Team notifications are hidden by marking the TeamEvent as read.
    """
    user_id = int(g.current_user["sub"])

    if notification_type == "join_request":
        join_request = db.session.get(JoinRequest, notification_id)
        if not join_request or join_request.status != "pending":
            return jsonify({"error": "notification_not_found"}), 404

        is_club_admin = db.session.query(Member).filter_by(
            user_id=user_id,
            club_id=join_request.club_id,
            is_admin=True,
        ).first()
        if not is_club_admin:
            return jsonify({"error": "notification_not_found"}), 404

        join_request.seen = True
        db.session.commit()
        return jsonify({"ok": True}), 200

    if notification_type == "club_request":
        if not g.current_user.get("is_admin"):
            return jsonify({"error": "notification_not_found"}), 404

        club_request = db.session.get(ClubRequest, notification_id)
        if not club_request or club_request.status != "pending":
            return jsonify({"error": "notification_not_found"}), 404

        club_request.seen = True
        db.session.commit()
        return jsonify({"ok": True}), 200

    team_notification_types = {
        "team_event",
        "match_confirmed",
        "elo_warning",
        "match_reminder",
        "team_invite",
    }
    if notification_type == "friendly_match_invite":
        invite = db.session.get(FriendlyMatchPlayer, notification_id)
        if (
            not invite
            or invite.user_id != user_id
            or invite.response_status != "pending"
        ):
            return jsonify({"error": "notification_not_found"}), 404

        invite.notification_dismissed = True
        db.session.commit()
        return jsonify({"ok": True}), 200

    if notification_type not in team_notification_types:
        return jsonify({"error": "notification_not_found"}), 404

    team_event = db.session.get(TeamEvent, notification_id)
    if not team_event or team_event.target_id != user_id:
        return jsonify({"error": "notification_not_found"}), 404

    if notification_type == "team_invite":
        team_event.notification_dismissed = True
    else:
        team_event.read = True
    db.session.commit()
    return jsonify({"ok": True}), 200
