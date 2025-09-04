from chitapp import create_app
import sys
import os

def main():
    try:
        print("Creating app...", file=sys.stderr)
        app = create_app()
        
        print("Starting server...", file=sys.stderr)
        app.run(host='127.0.0.1', port=8080, debug=True, use_reloader=False)
    except Exception as e:
        print("Error:", str(e), file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
