from chitapp import create_app
import requests
import threading
import time
import sys
import json

def run_server():
    app = create_app()
    app.run(host='127.0.0.1', port=8080, debug=False, use_reloader=False)

def test_chat_flow():
    print("Waiting for server to start...")
    time.sleep(2)
    
    base_url = "http://127.0.0.1:8080"
    headers = {
        "Content-Type": "application/json"
    }
    
    try:
        # Login first
        print("\nTesting login...")
        response = requests.post(
            f"{base_url}/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123"
            },
            headers=headers
        )
        print(f"Login status: {response.status_code}")
        token = response.json()["access_token"]
        
        # Add token to headers
        headers["Authorization"] = f"Bearer {token}"
        
        # Send a message
        print("\nSending message...")
        response = requests.post(
            f"{base_url}/chat/message",
            json={"message": "Hi!"},
            headers=headers
        )
        print(f"Message status: {response.status_code}")
        print(f"Message response: {json.dumps(response.json(), indent=2)}")
        
        # Get chat history
        print("\nGetting chat history...")
        response = requests.get(
            f"{base_url}/chat/history",
            headers=headers
        )
        print(f"History status: {response.status_code}")
        print(f"History response: {json.dumps(response.json(), indent=2)}")
        
        sys.exit(0)
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)

def main():
    # Start server in a thread
    server_thread = threading.Thread(target=run_server)
    server_thread.daemon = True
    server_thread.start()
    
    # Run test in main thread
    test_chat_flow()

if __name__ == '__main__':
    main()
