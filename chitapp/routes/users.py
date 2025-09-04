# app/routes/users.py
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from chitapp import db
from chitapp.models import User, Feedback, UserPreference

bp = Blueprint('users', __name__)

@bp.route('/preferences', methods=['GET'])
@jwt_required()
def get_preferences():
    try:
        current_user_id = get_jwt_identity()
        
        preferences = UserPreference.query.filter_by(user_id=current_user_id).all()
        
        return jsonify({
            'preferences': {pref.preference_key: pref.preference_value for pref in preferences}
        }), 200
        
    except Exception as e:
        return jsonify({'error': 'Failed to get preferences', 'details': str(e)}), 500

@bp.route('/preferences', methods=['POST'])
@jwt_required()
def set_preference():
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data or not data.get('key') or not data.get('value'):
            return jsonify({'error': 'Key and value are required'}), 400
        
        # Check if preference already exists
        preference = UserPreference.query.filter_by(
            user_id=current_user_id, 
            preference_key=data['key']
        ).first()
        
        if preference:
            preference.preference_value = data['value']
        else:
            preference = UserPreference(
                user_id=current_user_id,
                preference_key=data['key'],
                preference_value=data['value']
            )
            db.session.add(preference)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Preference saved successfully',
            'preference': preference.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to save preference', 'details': str(e)}), 500

@bp.route('/feedback', methods=['POST'])
@jwt_required()
def submit_feedback():
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data or not data.get('rating'):
            return jsonify({'error': 'Rating is required'}), 400
        
        feedback = Feedback(
            user_id=current_user_id,
            rating=data['rating'],
            feedback_text=data.get('feedback_text', '')
        )
        
        db.session.add(feedback)
        db.session.commit()
        
        return jsonify({
            'message': 'Feedback submitted successfully',
            'feedback': feedback.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to submit feedback', 'details': str(e)}), 500

@bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        user = User.query.get(current_user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Update allowed fields
        if 'language_preference' in data:
            user.language_preference = data['language_preference']
        
        if 'theme' in data:
            user.theme = data['theme']
        
        db.session.commit()
        
        return jsonify({
            'message': 'Profile updated successfully',
            'user': user.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to update profile', 'details': str(e)}), 500