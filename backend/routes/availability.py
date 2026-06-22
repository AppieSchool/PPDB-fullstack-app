from flask import Blueprint, jsonify, request, g
from db import db, Availability, AvailabilitySlot, Member
from auth import token_required
from utils import get_member_for_user
from datetime import date, time
from matchmaking import run_auto_matchmaking_for_user
from flask import current_app

availability_bp = Blueprint('availability', __name__)

@availability_bp.route("", methods=["POST"])
@token_required
def save_availability():
    """
    Saves or updates the current user's availability (dates and/or time slots).
    Also triggers automatic matchmaking based on the updated availability.

    HTTP Methods: POST
    Response Codes: 200 (OK), 400 (Bad Request), 500 (Internal Server Error)

    Returns:
        Response: JSON response with a success message or error.
    """
    user_id = int(g.current_user['sub'])
    data = request.get_json()

    if not data or ('dates' not in data and 'slots' not in data):
        return jsonify({"error": "No dates selected."}), 400
    member = get_member_for_user(user_id)
    if not member:
        return jsonify({"error": "You have not joined a club yet."}), 400

    try:
        requested_dates = set()
        for date_str in data.get('dates', []):
            if not isinstance(date_str, str):
                continue
            try:
                requested_dates.add(date.fromisoformat(date_str))
            except ValueError:
                continue

        should_sync_slots = 'slots' in data
        requested_slots = set()
        if should_sync_slots:
            for slot in data.get('slots', []):
                if not isinstance(slot, dict):
                    continue
                try:
                    slot_date = date.fromisoformat(str(slot.get("date", "")))
                    start_time = time.fromisoformat(str(slot.get("start_time", "")))
                    end_time = time.fromisoformat(str(slot.get("end_time", "")))
                except ValueError:
                    continue

                if end_time <= start_time:
                    continue
                requested_slots.add((slot_date, start_time, end_time))
                requested_dates.add(slot_date)

        existing_records = db.session.query(Availability).filter_by(user_id=user_id).all()
        existing_dates = {record.date for record in existing_records}

        dates_to_add = requested_dates - existing_dates
        dates_to_remove = existing_dates - requested_dates

        if dates_to_remove:
            db.session.query(Availability).filter(
                Availability.user_id == user_id,
                Availability.date.in_(dates_to_remove)
            ).delete(synchronize_session=False)

        for d in dates_to_add:
            new_avail = Availability(
                user_id=user_id,
                date=d,
                is_available=True
            )
            db.session.add(new_avail)

        if should_sync_slots:
            existing_slots = db.session.query(AvailabilitySlot).filter_by(user_id=user_id).all()
            existing_slot_keys = {
                (slot.date, slot.start_time, slot.end_time)
                for slot in existing_slots
            }
            slots_to_add = requested_slots - existing_slot_keys
            slots_to_remove = existing_slot_keys - requested_slots

            if slots_to_remove:
                for slot_date, start_time, end_time in slots_to_remove:
                    db.session.query(AvailabilitySlot).filter(
                        AvailabilitySlot.user_id == user_id,
                        AvailabilitySlot.date == slot_date,
                        AvailabilitySlot.start_time == start_time,
                        AvailabilitySlot.end_time == end_time,
                    ).delete(synchronize_session=False)

            for slot_date, start_time, end_time in slots_to_add:
                db.session.add(AvailabilitySlot(
                    user_id=user_id,
                    date=slot_date,
                    start_time=start_time,
                    end_time=end_time,
                ))

        db.session.commit()

        try:
            run_auto_matchmaking_for_user(user_id)
        except Exception as exc:
            current_app.logger.exception("Automatic matchmaking failed after availability update: %s", exc)

        if dates_to_add and not dates_to_remove:
            message = "Added."
        elif dates_to_remove and not dates_to_add:
            message = "Removed."
        elif dates_to_add and dates_to_remove:
            message = "Added and removed."
        else:
            message = "Updated."

        return jsonify({"message": message}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Error while saving: {str(e)}"}), 500

@availability_bp.route("", methods=["GET"])
@token_required
def get_availability():
    """
    Fetches the availability settings for the current user.

    HTTP Methods: GET
    Response Codes: 200 (OK)

    Returns:
        Response: JSON response with a list of available dates and time slots.
    """
    user_id = int(g.current_user['sub'])

    member = db.session.query(Member).filter_by(user_id=user_id).first()
    if not member:
        return jsonify({"dates": []}), 200

    records = db.session.query(Availability).filter_by(user_id=user_id).all()
    slot_records = (
        db.session.query(AvailabilitySlot)
        .filter_by(user_id=user_id)
        .order_by(AvailabilitySlot.date.asc(), AvailabilitySlot.start_time.asc())
        .all()
    )

    dates = sorted(record.date.isoformat() for record in records)
    slots = [
        {
            "id": slot.id,
            "date": slot.date.isoformat(),
            "start_time": slot.start_time.strftime("%H:%M"),
            "end_time": slot.end_time.strftime("%H:%M"),
        }
        for slot in slot_records
    ]

    return jsonify({"dates": dates, "slots": slots}), 200
