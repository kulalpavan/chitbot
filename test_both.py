from chitapp import create_app
import requests
import threading
import time
import sys

def run_server():
    app = create_app()
    app.run(host='127.0.0.1', port=8080, debug=False, use_reloader=False)

def test_login():
    print("Waiting for server to start...")
    time.sleep(2)
    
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
    test_login()

if __name__ == '__main__':
    main()
