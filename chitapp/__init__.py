from flask import Flask, jsonify, request
import os
from dotenv import load_dotenv
from chitapp.models import db, User, bcrypt
from flask_jwt_extended import JWTManager
from authlib.integrations.flask_client import OAuth
from flask_cors import CORS

# Load environment variables
load_dotenv()

# Create extensions
jwt = JWTManager()
oauth = OAuth()

def create_app():
    # Initialize Flask app with root directory as static folder for HTML files
    app = Flask(__name__, 
                static_url_path='',
                static_folder=os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
    
    print(f"Static folder: {app.static_folder}")
    print(f"Static URL path: {app.static_url_path}")
    
    # Configure CORS
    CORS(app, 
         resources={r"/*": {"origins": "*"}},
         allow_headers=["Content-Type", "Authorization"],
         methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
         supports_credentials=True)

    # Load configuration
    app.config.from_object('config.DevelopmentConfig')
    
    # OAuth configs
    app.config['GOOGLE_CLIENT_ID'] = os.getenv('GOOGLE_CLIENT_ID')
    app.config['GOOGLE_CLIENT_SECRET'] = os.getenv('GOOGLE_CLIENT_SECRET')
    app.config['FACEBOOK_CLIENT_ID'] = os.getenv('FACEBOOK_CLIENT_ID')
    app.config['FACEBOOK_CLIENT_SECRET'] = os.getenv('FACEBOOK_CLIENT_SECRET')
    app.config['MICROSOFT_CLIENT_ID'] = os.getenv('MICROSOFT_CLIENT_ID')
    app.config['MICROSOFT_CLIENT_SECRET'] = os.getenv('MICROSOFT_CLIENT_SECRET')
    
    # Google Search API configs
    app.config['GOOGLE_SEARCH_API_KEY'] = os.getenv('GOOGLE_SEARCH_API_KEY')
    app.config['GOOGLE_SEARCH_ENGINE_ID'] = os.getenv('GOOGLE_SEARCH_ENGINE_ID')

    # Initialize extensions
    db.init_app(app)
    jwt.init_app(app)
    oauth.init_app(app)
    bcrypt.init_app(app)
    
    # Configure JWT
    @jwt.user_identity_loader
    def user_identity_lookup(user_id):
        return str(user_id)
    
    @jwt.user_lookup_loader
    def user_lookup_callback(_jwt_header, jwt_data):
        identity = jwt_data["sub"]
        with app.app_context():
            return db.session.execute(
                db.select(User).filter_by(id=int(identity))
            ).scalar_one_or_none()
    
    # Register OAuth providers
    oauth.register(
        name='google',
        client_id=app.config['GOOGLE_CLIENT_ID'],
        client_secret=app.config['GOOGLE_CLIENT_SECRET'],
        access_token_url='https://oauth2.googleapis.com/token',
        access_token_params=None,
        authorize_url='https://accounts.google.com/o/oauth2/v2/auth',
        authorize_params=None,
        api_base_url='https://www.googleapis.com/oauth2/v3/',
        client_kwargs={'scope': 'openid email profile'},
    )

    # Register blueprints
    from chitapp.routes import auth, chat
    app.register_blueprint(auth.bp)  # URL prefix is already set in the blueprint
    app.register_blueprint(chat.bp, url_prefix="/chat")
    
    # Print registered routes for debugging
    print("Registered Routes:")
    for rule in app.url_map.iter_rules():
        print(f"{rule.endpoint}: {rule.methods} - {rule}")

    @app.before_request
    def before_request():
        print(f"Request Method: {request.method}")
        print(f"Request Path: {request.path}")
        print(f"Request Headers: {dict(request.headers)}")
        if request.method == "POST":
            print(f"Request Data: {request.get_data()}")
    
    # Main routes
    @app.route('/')
    def serve_index():
        return app.send_static_file('index.html')

    @app.route('/register.html')
    def serve_register():
        return app.send_static_file('register.html')
    
    @app.route('/success.html')
    def serve_success():
        return app.send_static_file('success.html')
    
    @app.errorhandler(404)
    def handle_404(e):
        print(f"404 error for path: {request.path}")
        if request.path.startswith('/auth/'):
            return jsonify({"error": "Authentication endpoint not found"}), 404
        return app.send_static_file('index.html')
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return jsonify({"error": "Internal server error"}), 500
        
    @app.route('/health')
    def health_check():
        """Health check endpoint for cloud deployment"""
        try:
            # Test database connection
            db.session.execute('SELECT 1')
            return jsonify({
                'status': 'healthy',
                'database': 'connected'
            }), 200
        except Exception as e:
            return jsonify({
                'status': 'unhealthy',
                'database': str(e)
            }), 500

    return app
