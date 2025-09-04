# chitbot/routes/auth.py
from flask import Blueprint, request, jsonify, redirect, url_for, current_app
from flask_jwt_extended import create_access_token, create_refresh_token, jwt_required, get_jwt_identity
from chitapp import oauth
from chitapp.models import db, User
from chitapp.utils.validators import validate_email, validate_password
from datetime import datetime
import json
import secrets

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.route('/google')
def google_login():
    redirect_uri = url_for('auth.google_callback', _external=True)
    return oauth.google.authorize_redirect(redirect_uri)

@bp.route('/google/callback')
def google_callback():
    try:
        token = oauth.google.authorize_access_token()
        user_info = oauth.google.parse_id_token(token)
        email = user_info.get('email')
        
        # Check if user exists
        with db.session.begin():
            user = db.session.execute(
                db.select(User).filter_by(email=email)
            ).scalar_one_or_none()
            
            if not user:
                # Create new user
                username = user_info.get('name', '').replace(' ', '_').lower() + '_' + secrets.token_hex(4)
                user = User(
                    username=username,
                    email=email,
                    is_active=True
                )
                # Set a random password for OAuth users
                user.set_password(secrets.token_urlsafe(32))
                db.session.add(user)
            
        # Generate tokens
        access_token = create_access_token(identity=user.id)
        refresh_token = create_refresh_token(identity=user.id)
        
        # Redirect to frontend with tokens
        return redirect(f'/success.html#access_token={access_token}&refresh_token={refresh_token}')
        
    except Exception as e:
        return jsonify({'error': 'Google authentication failed', 'details': str(e)}), 500

@bp.route('/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        
        # Validate input
        if not data or not data.get('username') or not data.get('email') or not data.get('password'):
            return jsonify({'error': 'Username, email and password are required'}), 400
        
        if not validate_email(data['email']):
            return jsonify({'error': 'Invalid email format'}), 400
        
        if not validate_password(data['password']):
            return jsonify({'error': 'Password must be at least 8 characters long'}), 400
        
        with db.session.begin():
            # Check if user already exists
            existing_user = db.session.execute(
                db.select(User).filter(
                    db.or_(
                        User.username == data['username'],
                        User.email == data['email']
                    )
                )
            ).scalar_one_or_none()
            
            if existing_user:
                if existing_user.username == data['username']:
                    return jsonify({'error': 'Username already exists'}), 409
                else:
                    return jsonify({'error': 'Email already exists'}), 409
            
            # Create new user
            user = User(
                username=data['username'],
                email=data['email']
            )
            user.set_password(data['password'])
            
            db.session.add(user)
        
        # Generate tokens
        access_token = create_access_token(identity=user.id)
        refresh_token = create_refresh_token(identity=user.id)
        
        return jsonify({
            'message': 'User created successfully',
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict()
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Registration failed', 'details': str(e)}), 500

@bp.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        
        if not data or not data.get('email') or not data.get('password'):
            return jsonify({'error': 'Email and password are required'}), 400
        
        with db.session.begin():
            user = db.session.execute(
                db.select(User).filter_by(email=data['email'])
            ).scalar_one_or_none()
            
            if not user:
                return jsonify({'error': 'Invalid email or password'}), 401
            
            if not user.check_password(data['password']):
                return jsonify({'error': 'Invalid email or password'}), 401
            
            if not user.is_active:
                return jsonify({'error': 'Account is deactivated'}), 401
            
            # Update last login
            user.last_login = datetime.utcnow()
        
        # Generate tokens
        access_token = create_access_token(identity=user.id)
        refresh_token = create_refresh_token(identity=user.id)
        
        return jsonify({
            'message': 'Login successful',
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Login failed', 'details': str(e)}), 500

@bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    try:
        current_user_id = get_jwt_identity()
        access_token = create_access_token(identity=current_user_id)
        
        return jsonify({
            'access_token': access_token
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Token refresh failed', 'details': str(e)}), 500

@bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    try:
        current_user_id = get_jwt_identity()
        user = db.session.get(User, int(current_user_id))
        
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        return jsonify({
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get user', 'details': str(e)}), 500