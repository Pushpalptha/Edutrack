import requests
import json

BASE_URL = "http://localhost:8000"

def test_clerk_sync():
    print("Testing /clerk-sync endpoint...")
    
    # Test Data
    payload = {
        "clerkUserId": "user_2test123",
        "email": "test_sync@example.com",
        "name": "Test Sync User",
        "role": "Parent"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/clerk-sync", json=payload)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.json()}")
        
        if response.status_code == 200:
            print("Successfully synced test user.")
        else:
            print("Failed to sync test user.")
            
    except Exception as e:
        print(f"Error during test: {e}")

if __name__ == "__main__":
    # Note: Backend must be running for this to work
    test_clerk_sync()
