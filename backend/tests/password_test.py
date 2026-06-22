from tests.utils import expire_token, get_reset_token, register_user


# ---------------------------------------------------------------------------
# Step 1: forgot-password endpoint
# ---------------------------------------------------------------------------

def test_forgot_password_known_email(client, clean_users_db):
    """Known email → always 200 + neutral message."""
    register_user(client)
    res = client.post("/api/auth/forgot-password", json={"email": "john.doe@gmail.com"})
    assert res.status_code == 200, res.get_json()
    assert "message" in res.get_json()


def test_forgot_password_unknown_email(client, clean_users_db):
    """Unknown email → also 200 (prevent user enumeration)."""
    res = client.post("/api/auth/forgot-password", json={"email": "nonexistent@gmail.com"})
    assert res.status_code == 200, res.get_json()
    assert "message" in res.get_json()


def test_forgot_password_missing_email(client, clean_users_db):
    """No email provided → 400."""
    res = client.post("/api/auth/forgot-password", json={})
    assert res.status_code == 400, res.get_json()
    assert "error" in res.get_json()


def test_forgot_password_creates_token(client, clean_users_db):
    """After a request, there must be a token in the database."""
    register_user(client)
    client.post("/api/auth/forgot-password", json={"email": "john.doe@gmail.com"})
    token = get_reset_token(client, "john.doe@gmail.com")
    assert token is not None


# ---------------------------------------------------------------------------
# Step 2: reset-password endpoint
# ---------------------------------------------------------------------------

def test_reset_password_success(client, clean_users_db):
    """Valid token + new password → 200 and login with new password works."""
    email, _ = register_user(client)
    client.post("/api/auth/forgot-password", json={"email": email})
    token = get_reset_token(client, email)

    res = client.post("/api/auth/reset-password", json={
        "token": token,
        "new_password": "newpassword123"
    })
    assert res.status_code == 200, res.get_json()
    assert "message" in res.get_json()

    login_res = client.post("/api/auth/login", json={
        "email": email,
        "password": "newpassword123"
    })
    assert login_res.status_code == 200, login_res.get_json()


def test_reset_password_old_password_no_longer_works(client, clean_users_db):
    """Old password should no longer work after reset."""
    email, old_password = register_user(client)
    client.post("/api/auth/forgot-password", json={"email": email})
    token = get_reset_token(client, email)

    client.post("/api/auth/reset-password", json={
        "token": token,
        "new_password": "newpassword123"
    })

    login_res = client.post("/api/auth/login", json={"email": email, "password": old_password})
    assert login_res.status_code == 401, login_res.get_json()


def test_reset_password_token_can_only_be_used_once(client, clean_users_db):
    """Using the same token a second time → 400."""
    email, _ = register_user(client)
    client.post("/api/auth/forgot-password", json={"email": email})
    token = get_reset_token(client, email)

    client.post("/api/auth/reset-password", json={"token": token, "new_password": "newpassword123"})

    res2 = client.post("/api/auth/reset-password", json={"token": token, "new_password": "anotherone456"})
    assert res2.status_code == 400, res2.get_json()
    assert "error" in res2.get_json()


def test_reset_password_invalid_token(client, clean_users_db):
    """Invalid / made-up token → 400."""
    res = client.post("/api/auth/reset-password", json={
        "token": "thisisnotavalidtoken",
        "new_password": "password123"
    })
    assert res.status_code == 400, res.get_json()
    assert "error" in res.get_json()


def test_reset_password_expired_token(client, clean_users_db):
    """Expired token → 400."""
    email, _ = register_user(client)
    client.post("/api/auth/forgot-password", json={"email": email})
    token = get_reset_token(client, email)

    expire_token(client, token)

    res = client.post("/api/auth/reset-password", json={"token": token, "new_password": "password123"})
    assert res.status_code == 400, res.get_json()
    assert "error" in res.get_json()


def test_reset_password_too_short(client, clean_users_db):
    """New password shorter than 8 characters → 400."""
    email, _ = register_user(client)
    client.post("/api/auth/forgot-password", json={"email": email})
    token = get_reset_token(client, email)

    res = client.post("/api/auth/reset-password", json={"token": token, "new_password": "short"})
    assert res.status_code == 400, res.get_json()
    assert "error" in res.get_json()


def test_reset_password_missing_fields(client, clean_users_db):
    """Token or new_password missing → 400."""
    res = client.post("/api/auth/reset-password", json={"token": "abc123"})
    assert res.status_code == 400, res.get_json()
    assert "error" in res.get_json()

    res2 = client.post("/api/auth/reset-password", json={"new_password": "password123"})
    assert res2.status_code == 400, res2.get_json()
    assert "error" in res2.get_json()


def test_forgot_password_overwrites_old_token(client, clean_users_db):
    """Two requests in a row → only the last token is valid."""
    email, _ = register_user(client)

    client.post("/api/auth/forgot-password", json={"email": email})
    first_token = get_reset_token(client, email)

    client.post("/api/auth/forgot-password", json={"email": email})
    second_token = get_reset_token(client, email)

    assert first_token != second_token

    res = client.post("/api/auth/reset-password", json={"token": first_token, "new_password": "password123"})
    assert res.status_code == 400, res.get_json()

    res2 = client.post("/api/auth/reset-password", json={"token": second_token, "new_password": "password123"})
    assert res2.status_code == 200, res2.get_json()
