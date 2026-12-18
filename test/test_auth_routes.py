from sqlalchemy.orm import sessionmaker

from app.models import User
import create_authority


def test_citizen_registration_and_login_without_email_verification(
    client_for_user,
    test_database,
):
    db, _ = test_database
    client = client_for_user()

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "New Citizen",
            "email": "newcitizen@example.com",
            "password": "SecurePass123",
        },
    )

    assert registration.status_code == 201
    assert registration.json()["email"] == "newcitizen@example.com"
    assert "successfully" in registration.json()["message"].lower()

    user = db.query(User).filter_by(email="newcitizen@example.com").one()
    assert user.is_active is True

    login = client.post(
        "/api/auth/login",
        data={
            "username": "newcitizen@example.com",
            "password": "SecurePass123",
        },
    )

    assert login.status_code == 200
    assert login.json()["token_type"] == "bearer"
    assert login.json()["access_token"]


def test_duplicate_email_registration_rejected(client_for_user, test_database):
    db, data = test_database
    client = client_for_user()

    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Another Citizen",
            "email": data["citizen_one"].email,
            "password": "SecurePass123",
        },
    )

    assert response.status_code == 409
    assert db.query(User).filter_by(email=data["citizen_one"].email).count() == 1


def test_registration_rejects_short_password(client_for_user):
    client = client_for_user()

    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Citizen",
            "email": "shortpass@example.com",
            "password": "123",
        },
    )

    assert response.status_code == 422


def test_registration_rejects_whitespace_name(client_for_user):
    client = client_for_user()

    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "   ",
            "email": "whitespace@example.com",
            "password": "SecurePass123",
        },
    )

    assert response.status_code == 422


def test_registration_rejects_whitespace_password(client_for_user):
    client = client_for_user()

    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Citizen",
            "email": "spaces@example.com",
            "password": "        ",
        },
    )

    assert response.status_code == 422


def test_login_rejects_incorrect_password(client_for_user):
    client = client_for_user()

    client.post(
        "/api/auth/register",
        json={
            "full_name": "Login Citizen",
            "email": "login-citizen@example.com",
            "password": "SecurePass123",
        },
    )

    response = client.post(
        "/api/auth/login",
        data={
            "username": "login-citizen@example.com",
            "password": "WrongPassword123",
        },
    )

    assert response.status_code == 401


def test_login_rejects_inactive_user(client_for_user, test_database):
    db, data = test_database
    user = data["citizen_one"]

    from app.auth import hash_password

    user.password_hash = hash_password("SecurePass123")
    user.is_active = False
    db.commit()

    client = client_for_user()
    response = client.post(
        "/api/auth/login",
        data={
            "username": user.email,
            "password": "SecurePass123",
        },
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "This account is inactive."


def test_authority_creation_without_email_verification(
    client_for_user,
    test_database,
    monkeypatch,
    capsys,
):
    db, data = test_database
    session_factory = sessionmaker(bind=db.get_bind(), expire_on_commit=False)
    monkeypatch.setattr(create_authority, "SessionLocal", session_factory)

    department_id = data["sanitation_authority"].department_id
    answers = iter([
        "New Authority",
        "new-authority@example.com",
        str(department_id),
    ])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(answers))
    monkeypatch.setattr(create_authority, "getpass", lambda _prompt="": "SecurePass123")

    create_authority.main()

    authority = db.query(User).filter_by(
        email="new-authority@example.com"
    ).one()
    assert authority.role == "authority"
    assert authority.is_active is True
    assert "Authority created successfully" in capsys.readouterr().out

    client = client_for_user()
    login = client.post(
        "/api/auth/login",
        data={
            "username": authority.email,
            "password": "SecurePass123",
        },
    )
    assert login.status_code == 200
