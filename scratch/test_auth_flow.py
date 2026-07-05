import sys
import os

# Ensure the root workspace is in python path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_unauthenticated_dashboard_query_returns_401():
    print("Testing unauthenticated access to /api/dashboard/query...")
    response = client.post("/api/dashboard/query", json={"prompt": "Show all users"})
    assert response.status_code == 401, f"Expected 401, got {response.status_code}"
    print("Unauthenticated query test passed (401 returned).")

def test_unauthenticated_vector_memory_returns_401():
    print("Testing unauthenticated access to /api/memory/vector...")
    response = client.get("/api/memory/vector")
    assert response.status_code == 401, f"Expected 401, got {response.status_code}"
    print("Unauthenticated vector memory get test passed (401 returned).")

def test_full_otp_and_authorized_flow():
    print("Testing full OTP send and verify flow...")
    # 1. Send OTP
    contact = "test-user@querysense.io"
    send_response = client.post("/api/auth/otp/send", json={"contact": contact})
    assert send_response.status_code == 200, f"Expected 200, got {send_response.status_code}"
    send_data = send_response.json()
    assert send_data["status"] == "success"
    code = send_data["code"]
    print(f"OTP successfully requested. Verification code received: {code}")

    # 2. Verify OTP with incorrect code
    verify_bad = client.post("/api/auth/otp/verify", json={"contact": contact, "code": "000000"})
    assert verify_bad.status_code == 400
    print("Failed validation with bad code test passed (400 returned).")

    # 3. Verify OTP with correct code
    verify_good = client.post("/api/auth/otp/verify", json={"contact": contact, "code": code})
    assert verify_good.status_code == 200
    token_data = verify_good.json()
    assert token_data["status"] == "success"
    token = token_data["access_token"]
    print(f"OTP verification succeeded. JWT token obtained: {token[:15]}...")

    # 4. Access protected endpoint with token
    headers = {"Authorization": f"Bearer {token}"}
    
    # We validate a dummy memory call
    print("Testing authorized GET /api/memory/vector...")
    mem_get = client.get("/api/memory/vector", headers=headers)
    assert mem_get.status_code == 200
    mem_data = mem_get.json()
    assert mem_data["status"] == "success"
    assert mem_data["user"] == contact
    print("Authorized vector memories endpoint successfully accessed.")

    # 5. Access protected query with token (mock connection payload needed since it validates db connection)
    # Let's verify we get a connection failure/success instead of a 401 auth failure.
    print("Testing authorized /api/dashboard/query...")
    query_response = client.post(
        "/api/dashboard/query", 
        json={"prompt": "Show all tables", "connection_url": "sqlitecloud://host/db.db?apikey=abc"}, 
        headers=headers
    )
    # The DB lookup might fail (503/400) because it's a mock url, but it must NOT return 401.
    assert query_response.status_code != 401, "Should bypass 401 auth"
    print(f"Query authorization bypass passed. API returned status code: {query_response.status_code}")

if __name__ == "__main__":
    try:
        test_unauthenticated_dashboard_query_returns_401()
        test_unauthenticated_vector_memory_returns_401()
        test_full_otp_and_authorized_flow()
        print("\nAll integration tests passed successfully!")
    except AssertionError as e:
        print(f"\nTest assertion failed: {e}")
        sys.exit(1)
