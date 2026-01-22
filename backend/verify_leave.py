import requests
import json

BASE_URL = "http://127.0.0.1:8000"

def test_student_leave_flow():
    print("Testing Student Leave Flow...")
    # 1. Login as student
    login_data = {
        "username": "student@example.com", # Needs a real student email from DB
        "password": "password123"
    }
    # For testing, we might need to create a user or use an existing one.
    # Since I don't know the exact credentials, I'll check for endpoints first.
    
    try:
        # Check endpoints
        response = requests.get(f"{BASE_URL}/docs")
        if response.status_code == 200:
            print("Backend is up and running.")
        else:
            print(f"Backend returned status code: {response.status_code}")
            return

        # Try to fetch history without auth (should fail)
        response = requests.get(f"{BASE_URL}/leave/history")
        print(f"History without auth: {response.status_code} (Expected 401/403)")

    except Exception as e:
        print(f"Error connecting to backend: {e}")

if __name__ == "__main__":
    test_student_leave_flow()
