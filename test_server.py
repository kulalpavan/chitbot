import sys
import traceback
from chitapp import create_app
from waitress import serve

def main():
    try:
        print("Creating app...", file=sys.stderr)
        app = create_app()
        
        print("Starting server...", file=sys.stderr)
        serve(app, listen='*:8080', threads=1)
    except Exception as e:
        print("Error:", str(e), file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
