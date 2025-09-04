# app/routes/chat.py
import re
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from chitapp.models import db, Conversation, User
from chitapp.service.ai_processor import AIProcessor

bp = Blueprint('chat', __name__)

@bp.route('/message', methods=['POST'])
@jwt_required()
def process_message():
    try:
        current_user_id = get_jwt_identity()
        data = request.get_json()
        
        if not data or not data.get('message'):
            return jsonify({'error': 'Message is required'}), 400
        
        with db.session.begin():
            user = db.session.get(User, int(current_user_id))
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            # Process the message with AI
            processor = AIProcessor()
            response = processor.process_query(
                query=data['message'],
                user_id=current_user_id,
                lang=user.language_preference or 'auto'
            )
            
            # Store conversation in database
            conversation = Conversation(
                user_id=int(current_user_id),
                query=data['message'],
                response=response['response'],
                response_type=response['type'],
                language=response['lang']
            )
            
            db.session.add(conversation)
        
        # Force fix spacing at the route level
        def force_fix_spacing(text):
            if not text or not isinstance(text, str):
                return text
                
            # Add spaces between words using word boundaries
            text = re.sub(r'([a-z])([A-Z])', r'\1 \2', text)
            text = re.sub(r'([A-Za-z])(\d)', r'\1 \2', text)
            text = re.sub(r'(\d)([A-Za-z])', r'\1 \2', text)
            
            # Add spaces around emojis
            text = re.sub(r'(\S)([\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF])', r'\1 \2', text)
            text = re.sub(r'([\U0001F300-\U0001F9FF\u2600-\u26FF\u2700-\u27BF])(\S)', r'\1 \2', text)
            
            # Fix spacing around punctuation
            text = re.sub(r'\s*([.,!?])\s*', r'\1 ', text)
            
            # Remove multiple spaces and trim
            text = re.sub(r'\s+', ' ', text)
            return text.strip()
            
        # Apply spacing fix to response
        fixed_response = force_fix_spacing(response['response'])
        
        return jsonify({
            'response': fixed_response,
            'type': response['type'],
            'lang': response['lang']
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to process message', 'details': str(e)}), 500

@bp.route('/history', methods=['GET'])
@jwt_required()
def get_conversation_history():
    try:
        current_user_id = get_jwt_identity()
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        with db.session.begin():
            conversations = db.session.execute(
                db.select(Conversation)
                .filter_by(user_id=int(current_user_id))
                .order_by(Conversation.created_at.desc())
            ).scalars().all()
            
            history = []
            for conv in conversations:
                # Add user message
                history.append({
                    'content': conv.query,
                    'sender': 'user'
                })
                # Add bot response
                history.append({
                    'content': conv.response,
                    'sender': 'bot'
                })
            
            # Calculate pagination info
            total = len(conversations)
            pages = (total + per_page - 1) // per_page
            start = (page - 1) * per_page
            end = min(start + per_page, total)
            
            return jsonify({
                'history': history[start:end],
                'total': total,
                'pages': pages,
                'current_page': page
            }), 200
        
    except Exception as e:
        print("Error getting history:", str(e))
        import traceback
        traceback.print_exc()
        return jsonify({'error': 'Failed to get conversation history', 'details': str(e)}), 500

@bp.route('/clear', methods=['DELETE'])
@jwt_required()
def clear_conversation_history():
    try:
        current_user_id = get_jwt_identity()
        
        # Delete all conversations for the user
        Conversation.query.filter_by(user_id=current_user_id).delete()
        db.session.commit()
        
        return jsonify({'message': 'Conversation history cleared successfully'}), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': 'Failed to clear conversation history', 'details': str(e)}), 500
