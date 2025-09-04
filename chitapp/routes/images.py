# app/routes/images.py
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from chitapp import db
from chitapp.models import Conversation, User
from chitapp.service.image_generator import ImageGenerator

bp = Blueprint('images', __name__)
image_generator = ImageGenerator()

@bp.route('/generate', methods=['POST'])
@jwt_required()
def generate_image():
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data or not data.get('prompt'):
            return jsonify({'error': 'Prompt is required'}), 400
        
        user = User.query.get(current_user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Generate image
        image_data = image_generator.generate_image(data['prompt'])
        
        # Store in conversation history
        conversation = Conversation(
            user_id=current_user_id,
            query=data['prompt'],
            response=image_data if isinstance(image_data, str) else "Image generated",
            response_type='image',
            language=user.language_preference or 'en'
        )
        
        db.session.add(conversation)
        db.session.commit()
        
        return jsonify({
            'image': image_data,
            'message': 'Image generated successfully'
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to generate image', 'details': str(e)}), 500