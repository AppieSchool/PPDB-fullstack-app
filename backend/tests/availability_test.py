from tests.utils import auth_header, register, setup_club_for_user

class TestAvailability:
    def test_get_availability_unauthenticated(self, client):
        res = client.get("/api/availability")
        assert res.status_code == 401

    def test_get_availability_no_club(self, client, clean_users_db):
        register(client)
        headers = auth_header(client)

        res = client.get("/api/availability", headers=headers)
        assert res.status_code == 200
        assert res.get_json()["dates"] == []

    def test_post_availability_unauthenticated(self, client):
        res = client.post("/api/availability", json={"dates": ["2026-03-15"]})
        assert res.status_code == 401

    def test_post_availability_no_dates_field(self, client, clean_users_db):
        register(client)
        headers = auth_header(client)

        res = client.post("/api/availability", json={}, headers=headers)
        assert res.status_code == 400
        assert "No dates selected" in res.get_json()["error"]

    def test_post_availability_no_club(self, client, clean_users_db):
        register(client)
        headers = auth_header(client)

        res = client.post("/api/availability", json={"dates": ["2026-03-15"]}, headers=headers)
        assert res.status_code == 400
        assert "not joined a club yet" in res.get_json()["error"]

    def test_post_availability_success(self, client, app, clean_users_db):
        register(client)
        setup_club_for_user(app)
        headers = auth_header(client)

        res = client.post("/api/availability", json={"dates": ["2026-03-15", "2026-03-16"]}, headers=headers)
        assert res.status_code == 200
        assert res.get_json()["message"] == "Added."

        res_get = client.get("/api/availability", headers=headers)
        assert res_get.status_code == 200

        dates = res_get.get_json()["dates"]
        assert "2026-03-15" in dates
        assert "2026-03-16" in dates
        assert len(dates) == 2

    def test_post_availability_invalid_dates_ignored(self, client, app, clean_users_db):
        register(client)
        setup_club_for_user(app)
        headers = auth_header(client)

        res = client.post("/api/availability", json={"dates": ["2026-03-15", "not-a-date"]}, headers=headers)
        assert res.status_code == 200

        res_get = client.get("/api/availability", headers=headers)
        dates = res_get.get_json()["dates"]
        assert "2026-03-15" in dates
        assert "not-a-date" not in dates
        assert len(dates) == 1

    def test_post_availability_update_add_and_remove(self, client, app, clean_users_db):
        register(client)
        setup_club_for_user(app)
        headers = auth_header(client)

        client.post("/api/availability", json={"dates": ["2026-03-10", "2026-03-11"]}, headers=headers)

        res = client.post("/api/availability", json={"dates": ["2026-03-10", "2026-03-12"]}, headers=headers)
        assert res.status_code == 200

        res_get = client.get("/api/availability", headers=headers)
        dates = res_get.get_json()["dates"]

        assert "2026-03-10" in dates
        assert "2026-03-12" in dates
        assert "2026-03-11" not in dates
        assert len(dates) == 2

    def test_post_availability_slots_success(self, client, app, clean_users_db):
        register(client)
        setup_club_for_user(app)
        headers = auth_header(client)

        res = client.post("/api/availability", json={
            "dates": [],
            "slots": [
                {"date": "2026-05-10", "start_time": "18:00", "end_time": "20:00"},
                {"date": "2026-05-17", "start_time": "18:00", "end_time": "20:00"},
                {"date": "2026-05-24", "start_time": "20:00", "end_time": "18:00"},
            ],
        }, headers=headers)
        assert res.status_code == 200

        res_get = client.get("/api/availability", headers=headers)
        data = res_get.get_json()

        assert data["dates"] == ["2026-05-10", "2026-05-17"]
        assert len(data["slots"]) == 2
        assert data["slots"][0]["start_time"] == "18:00"
        assert data["slots"][0]["end_time"] == "20:00"
