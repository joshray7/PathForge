from tests.conftest import csrf_token


def test_signup_creates_account_and_redirects(client):
    r = client.get("/signup")
    t = csrf_token(r.data)

    r = client.post("/signup", data={
        "name": "Josh", "email": "josh@test.com", "password": "testpass123", "confirm_password": "testpass123", "csrf_token": t,
    }, follow_redirects=False)

    assert r.status_code == 302
    assert r.headers["Location"] == "/verify-notice"


def test_signup_with_mismatched_passwords_is_rejected(client):
    r = client.get("/signup")
    t = csrf_token(r.data)

    r = client.post("/signup", data={
        "name": "Josh", "email": "josh@test.com", "password": "testpass123",
        "confirm_password": "somethingelse", "csrf_token": t,
    })
    assert b"Passwords don&#39;t match" in r.data or b"don't match" in r.data


def test_signup_with_malformed_email_is_rejected(client):
    r = client.get("/signup")
    t = csrf_token(r.data)

    r = client.post("/signup", data={
        "name": "Josh", "email": "not-an-email", "password": "testpass123",
        "confirm_password": "testpass123", "csrf_token": t,
    })
    assert b"valid email" in r.data


def test_signup_without_csrf_token_is_rejected(client):
    """This is the exact protection we added — proves a forged request
    (no token at all) can't create an account."""
    r = client.post("/signup", data={
        "name": "Attacker", "email": "attack@test.com", "password": "testpass123",
    })
    assert r.status_code == 400


def test_signup_with_forged_csrf_token_is_rejected(client):
    r = client.post("/signup", data={
        "name": "Attacker", "email": "attack2@test.com", "password": "testpass123",
        "csrf_token": "not-a-real-token",
    })
    assert r.status_code == 400


def test_duplicate_email_is_rejected(client):
    r = client.get("/signup")
    t = csrf_token(r.data)
    client.post("/signup", data={
        "name": "Josh", "email": "josh@test.com", "password": "testpass123", "confirm_password": "testpass123", "csrf_token": t,
    })
    client.get("/logout")

    r = client.get("/signup")
    t = csrf_token(r.data)
    r = client.post("/signup", data={
        "name": "Someone Else", "email": "josh@test.com", "password": "testpass123", "confirm_password": "testpass123", "csrf_token": t,
    })
    assert b"already exists" in r.data


def test_login_with_wrong_password_shows_error(client):
    r = client.get("/signup")
    t = csrf_token(r.data)
    client.post("/signup", data={
        "name": "Josh", "email": "josh@test.com", "password": "testpass123", "confirm_password": "testpass123", "csrf_token": t,
    })
    client.get("/logout")

    r = client.get("/login")
    t = csrf_token(r.data)
    r = client.post("/login", data={"email": "josh@test.com", "password": "wrongpassword", "csrf_token": t})
    assert b"Incorrect email or password" in r.data


def test_protected_route_redirects_when_logged_out(client):
    r = client.get("/dashboard", follow_redirects=False)
    assert r.status_code == 302
    assert "/login" in r.headers["Location"]


def test_login_rate_limit_blocks_after_ten_attempts(client):
    """Proves the brute-force protection actually works: 10 wrong-password
    attempts go through normally, the 11th gets hard-blocked."""
    r = client.get("/login")
    t = csrf_token(r.data)

    for _ in range(10):
        r = client.post("/login", data={"email": "nobody@test.com", "password": "wrong", "csrf_token": t})
        assert r.status_code == 200

    r = client.post("/login", data={"email": "nobody@test.com", "password": "wrong", "csrf_token": t})
    assert r.status_code == 429