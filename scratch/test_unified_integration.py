import sys
import os
import time

# Add root directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from main import app, query_local_db

client = TestClient(app)

def test_sqlite_schema_init():
    print("Testing local SQLite database schema initialization...")
    # Check tables exist
    users_schema = query_local_db("PRAGMA table_info(users)", fetchall=True)
    otp_schema = query_local_db("PRAGMA table_info(otp_auth)", fetchall=True)
    memory_schema = query_local_db("PRAGMA table_info(user_context_memory)", fetchall=True)
    
    assert len(users_schema) > 0, "Users table does not exist."
    assert len(otp_schema) > 0, "OTP Auth table does not exist."
    assert len(memory_schema) > 0, "User context memory table does not exist."
    
    print("SQLite tables verified successfully.")

def test_otp_lifecycle_and_user_creation():
    print("Testing OTP request lifecycle...")
    email = "integration-tester@querysense.io"
    
    # 1. Request OTP
    response = client.post("/api/auth/send-otp", json={"email": email})
    assert response.status_code == 200, f"Failed to send OTP: {response.text}"
    res_data = response.json()
    assert res_data["status"] == "success"
    code = res_data["code"]
    print(f"OTP Sent successfully. Verification code generated: {code}")
    
    # Check stored in SQLite
    stored = query_local_db("SELECT otp_code FROM otp_auth WHERE email = ?", (email,), fetchone=True)
    assert stored is not None
    assert stored["otp_code"] == code
    
    # 2. Verify with invalid code
    verify_bad = client.post("/api/auth/verify-otp", json={"email": email, "code": "000000"})
    assert verify_bad.status_code == 400
    
    # 3. Verify with correct code
    verify_good = client.post("/api/auth/verify-otp", json={"email": email, "code": code})
    assert verify_good.status_code == 200
    token_data = verify_good.json()
    token = token_data["access_token"]
    assert token_data["email"] == email
    print("OTP verification succeeded. Signed JWT generated.")
    
    # Verify user was created in database
    user_row = query_local_db("SELECT email FROM users WHERE email = ?", (email,), fetchone=True)
    assert user_row is not None
    assert user_row["email"] == email
    print(f"Verified user '{email}' registered in the users table.")
    
    return token, email

def test_protected_dashboard_query_and_history(token, email):
    print("Testing protected /api/dashboard/query API execution...")
    headers = {"Authorization": f"Bearer {token}"}
    
    # Perform query
    payload = {
        "prompt": "Show all tables",
        "connection_url": "sqlitecloud://host/database.db?apikey=abc"
    }
    response = client.post("/api/dashboard/query", json=payload, headers=headers)
    assert response.status_code != 401, "Failed JWT authentication check"
    print(f"API Authorization check passed. Status code: {response.status_code}")
    
    # Check user context memory logged prompt in database
    memory_rows = query_local_db("SELECT raw_prompt, response FROM user_context_memory WHERE email = ?", (email,), fetchall=True)
    assert len(memory_rows) > 0, "No records written to user_context_memory."
    assert memory_rows[0]["raw_prompt"] == "Show all tables"
    print("Verified record logged in user_context_memory SQLite table.")

    # Test /api/dashboard/history endpoint
    history_response = client.get("/api/dashboard/history", headers=headers)
    assert history_response.status_code == 200
    hist_data = history_response.json()
    assert len(hist_data["history"]) > 0
    assert hist_data["history"][0]["prompt"] == "Show all tables"
    print("Verified query history successfully retrieved.")

if __name__ == "__main__":
    try:
        test_sqlite_schema_init()
        token, email = test_otp_lifecycle_and_user_creation()
        test_protected_dashboard_query_and_history(token, email)
        print("\nAll integration checks passed perfectly!")
    except AssertionError as e:
        print(f"\nAssertion error encountered: {e}")
        sys.exit(1)
