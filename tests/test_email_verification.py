from tests.conftest import csrf_token


def test_unverified_user_is_blocked_from_dashboard(client):
    r = client.get("/signup")
    t = csrf_token(r.data)
    client.post("/signup", data={
        "name": "Josh", "email": "josh@test.com", "password": "testpass123",
        "confirm_password": "testpass123", "csrf_token": t,
    })

    r = client.get("/dashboard", follow_redirects=False)
    assert r.status_code == 302
    assert r.headers["Location"] == "/verify-notice"


def test_unverified_user_can_still_reach_home_and_logout(client):
    """The gate should only block the product itself, not the public
    landing page or the ability to log out."""
    r = client.get("/signup")
    t = csrf_token(r.data)
    client.post("/signup", data={
        "name": "Josh", "email": "josh@test.com", "password": "testpass123",
        "confirm_password": "testpass123", "csrf_token": t,
    })

    r = client.get("/")
    assert r.status_code == 200

    r = client.get("/logout", follow_redirects=False)
    assert r.status_code == 302


def test_valid_verification_link_unlocks_the_dashboard(client, app):
    from services.email_service import generate_verification_token

    r = client.get("/signup")
    t = csrf_token(r.data)
    client.post("/signup", data={
        "name": "Josh", "email": "josh@test.com", "password": "testpass123",
        "confirm_password": "testpass123", "csrf_token": t,
    })

    with app.app_context():
        token = generate_verification_token("josh@test.com")

    r = client.get(f"/verify-email/{token}", follow_redirects=False)
    assert r.status_code == 302
    assert r.headers["Location"] == "/get-started"

    # Now the gate should let them through
    r = client.get("/dashboard", follow_redirects=False)
    assert r.headers["Location"] != "/verify-notice"


def test_invalid_verification_token_is_rejected(client):
    r = client.get("/signup")
    t = csrf_token(r.data)
    client.post("/signup", data={
        "name": "Josh", "email": "josh@test.com", "password": "testpass123",
        "confirm_password": "testpass123", "csrf_token": t,
    })

    r = client.get("/verify-email/not-a-real-token", follow_redirects=False)
    assert r.status_code == 302
    assert r.headers["Location"] == "/verify-notice"  # still logged in, sent back to try again

    # Still unverified — the gate should still be blocking them
    r = client.get("/dashboard", follow_redirects=False)
    assert r.headers["Location"] == "/verify-notice"


def test_expired_verification_token_is_rejected(client, app):
    from services.email_service import generate_verification_token, verify_token

    with app.app_context():
        token = generate_verification_token("josh@test.com")
        # max_age=-1, not 0 — itsdangerous rounds to whole seconds, so a
        # token checked in the same second it was issued has age=0, and
        # 0 > 0 is False (not expired). -1 removes that timing ambiguity.
        result = verify_token(token, max_age=-1)

    assert result is None


def test_resend_verification_sends_again(client):
    r = client.get("/signup")
    t = csrf_token(r.data)
    client.post("/signup", data={
        "name": "Josh", "email": "josh@test.com", "password": "testpass123",
        "confirm_password": "testpass123", "csrf_token": t,
    })

    r = client.get("/verify-notice")
    t = csrf_token(r.data)
    r = client.post("/resend-verification", data={"csrf_token": t}, follow_redirects=False)
    assert r.status_code == 302
    assert r.headers["Location"] == "/verify-notice"