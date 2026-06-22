from db import User, EmailVerificationToken, db
from tests.utils import BASE_USER, get_verification_token

def test_email_verification_flow(client, clean_users_db):
    # 1. Register
    payload = BASE_USER.copy()
    payload["email"] = "verify.me@gmail.com"
    res = client.post("/api/auth/register", json=payload)
    assert res.status_code == 201
    
    with client.application.app_context():
        user = User.query.filter_by(email="verify.me@gmail.com").first()
        assert user is not None
        assert user.is_verified is False

    # 2. Try to login (should fail)
    res_login = client.post("/api/auth/login", json={
        "email": "verify.me@gmail.com",
        "password": payload["password"]
    })
    assert res_login.status_code == 401
    assert "Email not verified" in res_login.get_json()["error"]

    # 3. Get token and verify
    token = get_verification_token(client, user.id)
    res_verify = client.post("/api/auth/verify-email", json={"token": token})
    assert res_verify.status_code == 200
    assert "Email verified successfully" in res_verify.get_json()["message"]

    # 4. Try to login (should succeed)
    res_login_2 = client.post("/api/auth/login", json={
        "email": "verify.me@gmail.com",
        "password": payload["password"]
    })
    assert res_login_2.status_code == 200
    assert "token" in res_login_2.get_json()

def test_change_email_verification(client, clean_users_db):
    # 1. Register and login
    payload = BASE_USER.copy()
    payload["email"] = "original@gmail.com"
    client.post("/api/auth/register", json=payload)
    
    with client.application.app_context():
        user = User.query.filter_by(email="original@gmail.com").first()
        user.is_verified = True
        user_id = user.id
        db.session.commit()
    
    login_res = client.post("/api/auth/login", json={
        "email": "original@gmail.com",
        "password": payload["password"]
    })
    token = login_res.get_json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Request email change
    res_change = client.put("/api/profile/change-email", json={
        "new_email": "new.email@gmail.com",
        "password": payload["password"]
    }, headers=headers)
    assert res_change.status_code == 200
    assert "Verification email sent" in res_change.get_json()["message"]

    with client.application.app_context():
        user = User.query.filter_by(id=user_id).first()
        assert user.email == "original@gmail.com" # Should not have changed yet

    # 3. Verify new email
    v_token = get_verification_token(client, user_id)
    res_verify = client.post("/api/auth/verify-email", json={"token": v_token})
    assert res_verify.status_code == 200

    with client.application.app_context():
        user = User.query.filter_by(id=user_id).first()
        assert user.email == "new.email@gmail.com"

def test_verify_invalid_token(client, clean_users_db):
    res = client.post("/api/auth/verify-email", json={"token": "invalid-token"})
    assert res.status_code == 400
    assert "Invalid" in res.get_json()["error"]
