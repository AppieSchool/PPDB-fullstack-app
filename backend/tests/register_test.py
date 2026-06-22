from db import User


def test_register_success(client, clean_users_db):
    payload = {
        "first_name": "john",
        "last_name": "doe",
        "email": "john.doe@gmail.com",
        "date_of_birth": "2000-05-15",
        "bio": "I like playing tennis",
        "is_admin": False,
        "password": "secret123",
    }

    res = client.post("/api/auth/register", json=payload)

    assert res.status_code == 201, res.get_json()
    data = res.get_json()
    assert data["message"] == "User registered successfully. Please check your email to verify your account."
    
    with client.application.app_context():
        user = User.query.filter_by(email="john.doe@gmail.com").first()
        assert user is not None
        assert user.is_verified is False


def test_register_missing_fields(client, clean_users_db):
    payload = {
        "first_name": "john",
        "last_name": "Doe",
        # email is missing
        "date_of_birth": "2000-05-15",
        "bio": "I like playing tennis",
        "is_admin": False,
        "password": "secret123",
    }

    res = client.post("/api/auth/register", json=payload)

    assert res.status_code == 400, res.get_json()
    data = res.get_json()
    assert data["error"] == "Missing field: email"


def test_register_duplicate_email(client, clean_users_db):
    payload = {
        "first_name": "john",
        "last_name": "doe",
        "email": "john.doe@gmail.com",
        "date_of_birth": "2000-05-15",
        "bio": "I like playing tennis",
        "is_admin": False,
        "password": "secret123",
    }

    res = client.post("/api/auth/register", json=payload)
    assert res.status_code == 201, res.get_json()

    # Second registration with the same email should fail
    res2 = client.post("/api/auth/register", json=payload)
    assert res2.status_code == 400, res2.get_json()
    data = res2.get_json()
    assert data["error"] == "Email already registered"


def test_register_invalid_json(client, clean_users_db):
    res = client.post("/api/auth/register", data="not a json", content_type="application/json")
    assert res.status_code == 400, res.get_json()
    data = res.get_json()
    assert "error" in data


def test_register_stores_gender_and_phone(client, clean_users_db):
    payload = {
        "first_name": "john",
        "last_name": "doe",
        "email": "john.with.phone@gmail.com",
        "date_of_birth": "2000-05-15",
        "password": "secret123",
        "gender": "male",
        "phone_number": "+32 470 11 12 22",
    }
    res = client.post("/api/auth/register", json=payload)
    assert res.status_code == 201, res.get_json()

    with client.application.app_context():
        user = User.query.filter_by(email="john.with.phone@gmail.com").first()
        assert user is not None
        assert user.gender.value == "male"
        assert user.phone_number == "+32470111222"


def test_register_rejects_invalid_gender(client, clean_users_db):
    payload = {
        "first_name": "john",
        "last_name": "doe",
        "email": "john.invalid.gender@gmail.com",
        "date_of_birth": "2000-05-15",
        "password": "secret123",
        "gender": "invalid_gender",
    }
    res = client.post("/api/auth/register", json=payload)
    assert res.status_code == 400, res.get_json()
    assert res.get_json()["error"] == "Invalid gender value"


def test_register_rejects_invalid_phone_number(client, clean_users_db):
    payload = {
        "first_name": "john",
        "last_name": "doe",
        "email": "john.invalid.phone@gmail.com",
        "date_of_birth": "2000-05-15",
        "password": "secret123",
        "phone_number": "12345",
    }
    res = client.post("/api/auth/register", json=payload)
    assert res.status_code == 400, res.get_json()
    assert res.get_json()["error"] in ["Invalid phone number format", "Invalid phone number"]


def test_register_allows_empty_phone_number(client, clean_users_db):
    payload = {
        "first_name": "john",
        "last_name": "doe",
        "email": "john.empty.phone@gmail.com",
        "date_of_birth": "2000-05-15",
        "password": "secret123",
        "phone_number": "",
    }
    res = client.post("/api/auth/register", json=payload)
    assert res.status_code == 201, res.get_json()

    with client.application.app_context():
        user = User.query.filter_by(email="john.empty.phone@gmail.com").first()
        assert user is not None
        assert user.phone_number == ""
