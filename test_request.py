import requests
import json

def test_login():
    url = "http://127.0.0.1:8080/auth/login"
    data = {
        "email": "test@example.com",
        "password": "password123"
    }
    headers = {
        "Content-Type": "application/json"
    }
    
    try:
        print("Sending request...")
        response = requests.post(url, json=data, headers=headers)
        print(f"Status code: {response.status_code}")
        print(f"Response: {response.text}")
    except Exception as e:
        print(f"Error: {str(e)}")

if __name__ == '__main__':
    test_login()
