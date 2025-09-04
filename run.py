from chitapp import create_app
from chitapp.models import db, User
import os

def init_app():
    # Make sure the instance folder exists first
    instance_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance')
    os.makedirs(instance_path, exist_ok=True)
    
    # Create the Flask application instance
    app = create_app()
    
    # Config is loaded in create_app()
    
    # Enable development features
    app.config['DEVELOPMENT'] = True
    app.config['DEBUG'] = True
    app.config['TEMPLATES_AUTO_RELOAD'] = True
    app.jinja_env.auto_reload = True
    
    # Ensure no caching during development
    app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0
    
    return app

if __name__ == "__main__":
    print("Starting server...")
    
    # Get absolute path to the app directory
    app_dir = os.path.abspath(os.path.dirname(__file__))
    
    # Initialize the app with development settings
    app = init_app()
    
    # Additional development configurations
    app.config.update(
        SEND_FILE_MAX_AGE_DEFAULT=0,  # Disable caching of static files
        CORS_HEADERS='Content-Type',
        TEMPLATES_AUTO_RELOAD=True,  # Force template reloading
        ENV='development'  # Ensure we're in development mode
    )
    
    # Disable caching in response headers
    @app.after_request
    def add_header(response):
        response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '-1'
        return response
    
    # Initialize database and create test user
    with app.app_context():
        try:
            db.drop_all()  # Start with a fresh database
            db.create_all()
            print("Database tables created successfully")
            
            # Create a test user if none exists
            with db.session.begin():
                test_user = db.session.execute(
                    db.select(User).filter_by(email='test@example.com')
                ).scalar_one_or_none()
                
                if not test_user:
                    test_user = User(
                        username='testuser',
                        email='test@example.com'
                    )
                    test_user.set_password('password123')
                    test_user.is_active = True
                    db.session.add(test_user)
                    print("Created test user: test@example.com / password123")
        except Exception as e:
            print(f"Error during database initialization: {e}")
            db.session.rollback()
            raise
    
    # Start the development server
    port = 5000
    max_retries = 3
    
    for retry in range(max_retries):
        try:
            print(f" * Starting development server on port {port}...")
            print(f" * Access the application locally at http://127.0.0.1:{port}")
            print(f" * Press CTRL+C to quit")
            app.run(host='127.0.0.1', port=port, debug=True, use_reloader=True)
            break
        except OSError as e:
            if 'Address already in use' in str(e):
                print(f" * Port {port} is in use, trying port {port + 1}")
                port += 1
                if retry == max_retries - 1:
                    print(" * All ports are in use. Please free up a port and try again.")
                    raise
            else:
                print(f" * Error starting server: {e}")
                raise
