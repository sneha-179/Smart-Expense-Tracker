import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database import Base, get_db
from main import app
import os
from dotenv import load_dotenv

load_dotenv()


# SEPARATE TEST DATABASE
TEST_DATABASE_URL = os.getenv("DATABASE_URL").replace(
    "expense_tracker", "expense_tracker_test"
)

engine = create_engine(TEST_DATABASE_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# SETUP + TEARDOWN
@pytest.fixture(scope="session", autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


# override the real DB with test DB
@pytest.fixture(scope="function")
def db_session():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="function")
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            db_session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


# REUSABLE HELPER — registers + logs in
def get_auth_header(client, email="sneha@test.com", username="sneha", password="test1234"):
    # register first
    client.post("/auth/register", json={
        "username": username,
        "email": email,
        "password": password
    })

    # login and grab token
    response = client.post("/auth/login", json={
        "email": email,
        "password": password
    })

    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# AUTH TESTS
class TestAuth:

    def test_register_success(self, client):
        response = client.post("/auth/register", json={
            "username": "newuser",
            "email": "newuser@test.com",
            "password": "password123"
        })
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == "newuser@test.com"
        assert "password" not in data   # password should never be returned

    def test_register_duplicate_email(self, client):
        # register once
        client.post("/auth/register", json={
            "username": "user1",
            "email": "duplicate@test.com",
            "password": "pass123"
        })
        # try registering again with same email
        response = client.post("/auth/register", json={
            "username": "user2",
            "email": "duplicate@test.com",
            "password": "pass123"
        })
        assert response.status_code == 400
        assert "already registered" in response.json()["detail"]

    def test_login_success(self, client):
        client.post("/auth/register", json={
            "username": "loginuser",
            "email": "login@test.com",
            "password": "mypassword"
        })
        response = client.post("/auth/login", json={
            "email": "login@test.com",
            "password": "mypassword"
        })
        assert response.status_code == 200
        assert "access_token" in response.json()
        assert response.json()["token_type"] == "bearer"

    def test_login_wrong_password(self, client):
        response = client.post("/auth/login", json={
            "email": "login@test.com",
            "password": "wrongpassword"
        })
        assert response.status_code == 401

    def test_get_profile_without_token(self, client):
        # should be blocked — no token sent
        response = client.get("/auth/me")
        assert response.status_code == 401


# CATEGORY TESTS
class TestCategories:

    def test_get_default_categories(self, client):
        # default categories are seeded on register
        headers = get_auth_header(client, "cat@test.com", "catuser")
        response = client.get("/categories/", headers=headers)
        assert response.status_code == 200
        assert len(response.json()) >= 15   # we seed 18 by default

    def test_create_category(self, client):
        headers = get_auth_header(client, "cat2@test.com", "catuser2")
        response = client.post("/categories/", json={
            "name": "Side Hustle Income"
        }, headers=headers)
        assert response.status_code == 201
        assert response.json()["name"] == "Side Hustle Income"

    def test_create_duplicate_category(self, client):
        headers = get_auth_header(client, "cat3@test.com", "catuser3")
        client.post("/categories/", json={"name": "Duplicate"}, headers=headers)
        response = client.post("/categories/", json={"name": "Duplicate"}, headers=headers)
        assert response.status_code == 400

    def test_category_isolation(self, client):
        # user A creates a category
        headers_a = get_auth_header(client, "usera@test.com", "usera")
        headers_b = get_auth_header(client, "userb@test.com", "userb")

        create_resp = client.post("/categories/",
            json={"name": "User A Private"},
            headers=headers_a
        )
        cat_id = create_resp.json()["id"]

        # user B tries to access user A's category — should fail
        response = client.get(f"/categories/{cat_id}", headers=headers_b)
        assert response.status_code == 404   # zero data leakage ✅


# TRANSACTION TESTS
class TestTransactions:

    def test_create_transaction_with_category(self, client):
        headers = get_auth_header(client, "tr1@test.com", "truser1")

        # get a category id first
        categories = client.get("/categories/", headers=headers).json()
        cat_id = categories[0]["id"]

        response = client.post("/transactions/", json={
            "title": "Zomato order",
            "amount": 350.0,
            "description": "Dinner",
            "category_id": cat_id
        }, headers=headers)

        assert response.status_code == 201
        assert response.json()["amount"] == 350.0

    def test_create_transaction_ai_categorization(self, client):
        # no category_id sent — AI should auto assign one
        headers = get_auth_header(client, "tr2@test.com", "truser2")
        response = client.post("/transactions/", json={
            "title": "Netflix subscription",
            "amount": 199.0
        }, headers=headers)
        assert response.status_code == 201
        # category should have been auto assigned
        assert response.json()["category_id"] is not None

    def test_get_all_transactions(self, client):
        headers = get_auth_header(client, "tr3@test.com", "truser3")
        categories = client.get("/categories/", headers=headers).json()
        cat_id = categories[0]["id"]

        # create 2 transactions
        for i in range(2):
            client.post("/transactions/", json={
                "title": f"Expense {i}",
                "amount": 100.0 * (i + 1),
                "category_id": cat_id
            }, headers=headers)

        response = client.get("/transactions/", headers=headers)
        assert response.status_code == 200
        assert len(response.json()) >= 2

    def test_transaction_isolation(self, client):
        # user A creates a transaction
        headers_a = get_auth_header(client, "tra@test.com", "trausera")
        headers_b = get_auth_header(client, "trb@test.com", "trauserb")

        categories = client.get("/categories/", headers=headers_a).json()
        cat_id = categories[0]["id"]

        create_resp = client.post("/transactions/", json={
            "title": "User A private expense",
            "amount": 500.0,
            "category_id": cat_id
        }, headers=headers_a)

        txn_id = create_resp.json()["id"]

        # user B tries to access it — must fail
        response = client.get(f"/transactions/{txn_id}", headers=headers_b)
        assert response.status_code == 404   # zero data leakage ✅

    def test_update_transaction(self, client):
        headers = get_auth_header(client, "tr4@test.com", "truser4")
        categories = client.get("/categories/", headers=headers).json()
        cat_id = categories[0]["id"]

        create_resp = client.post("/transactions/", json={
            "title": "Old title",
            "amount": 100.0,
            "category_id": cat_id
        }, headers=headers)

        txn_id = create_resp.json()["id"]

        update_resp = client.put(f"/transactions/{txn_id}", json={
            "title": "Updated title",
            "amount": 200.0
        }, headers=headers)

        assert update_resp.status_code == 200
        assert update_resp.json()["title"] == "Updated title"
        assert update_resp.json()["amount"] == 200.0

    def test_delete_transaction(self, client):
        headers = get_auth_header(client, "tr5@test.com", "truser5")
        categories = client.get("/categories/", headers=headers).json()
        cat_id = categories[0]["id"]

        create_resp = client.post("/transactions/", json={
            "title": "To be deleted",
            "amount": 50.0,
            "category_id": cat_id
        }, headers=headers)

        txn_id = create_resp.json()["id"]

        delete_resp = client.delete(f"/transactions/{txn_id}", headers=headers)
        assert delete_resp.status_code == 204

        # verify it's actually gone
        get_resp = client.get(f"/transactions/{txn_id}", headers=headers)
        assert get_resp.status_code == 404

    def test_spending_summary(self, client):
        headers = get_auth_header(client, "tr6@test.com", "truser6")

        # create a transaction first so summary has data
        categories = client.get("/categories/", headers=headers).json()
        cat_id = categories[0]["id"]

        client.post("/transactions/", json={
            "title": "Test expense",
            "amount": 100.0,
            "category_id": cat_id
        }, headers=headers)

        response = client.get("/transactions/summary/by-category", headers=headers)
        assert response.status_code == 200
        # handle both cases — with and without transactions
        data = response.json()
        assert "total_spent" in data or "message" in data