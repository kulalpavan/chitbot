# app.py (Backend - Flask with SQLite Database)
from flask import Flask, request, jsonify, render_template, g
from flask_cors import CORS
import sqlite3
import re
import math
import logging
from deep_translator import GoogleTranslator
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
import io
import base64
import random
import textwrap
import os

app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Database configuration
DATABASE = 'chitbot.db'

def get_db():
    """Get database connection"""
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    """Close database connection at the end of request"""
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    """Initialize database with required tables"""
    with app.app_context():
        db = get_db()
        cursor = db.cursor()
        
        # Create users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT UNIQUE,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                preferred_language TEXT DEFAULT 'auto',
                theme TEXT DEFAULT 'light'
            )
        ''')
        
        # Create conversations table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                query TEXT,
                response TEXT,
                response_type TEXT,
                language TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        # Create feedback table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS feedback (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                rating INTEGER,
                feedback_text TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id)
            )
        ''')
        
        # Create user_preferences table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_preferences (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT,
                preference_key TEXT,
                preference_value TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id),
                UNIQUE(user_id, preference_key)
            )
        ''')
        
        db.commit()

class ChitBotAI:
    def __init__(self):
        self.calculator = Calculator()
        self.search_engine = GoogleSearch()
        self.feedback_manager = FeedbackManager()
        self.image_generator = ImageGenerator()
        
    def process_query(self, query, user_id=None, lang='auto'):
        try:
            # Get or create user
            if user_id and user_id != 'anonymous':
                user = self.feedback_manager.get_user(user_id)
                if not user:
                    self.feedback_manager.create_user(user_id)
                
                # Get user's preferred language if not specified
                if lang == 'auto':
                    user_prefs = self.feedback_manager.get_user_preferences(user_id)
                    lang = user_prefs.get('preferred_language', 'auto')
            
            # Detect language if auto
            if lang == 'auto':
                try:
                    detected = GoogleTranslator().detect(query)
                    lang = detected['language'] if detected['confidence'] > 0.5 else 'en'
                except:
                    lang = 'en'
            
            # Translate to English for processing if needed
            if lang != 'en':
                try:
                    query_en = GoogleTranslator(source='auto', target='en').translate(query)
                except:
                    query_en = query
            else:
                query_en = query
            
            # Check if it's a mathematical expression
            if self.calculator.is_math_expression(query_en):
                result = self.calculator.calculate(query_en)
                response_type = 'calculation'
            
            # Check if it's a search query
            elif self.is_search_query(query_en):
                result = self.search_engine.search(query_en)
                response_type = 'search'
            
            # Check if it's an image generation request
            elif self.is_image_request(query_en):
                result = self.image_generator.generate_image(query_en)
                response_type = 'image'
            
            # Otherwise, process as a general AI question
            else:
                result = self.generate_response(query_en, user_id)
                response_type = 'general'
            
            # Translate back to original language if needed
            if lang != 'en' and response_type != 'search' and response_type != 'image':
                try:
                    result = GoogleTranslator(source='en', target=lang).translate(result)
                except:
                    pass  # Keep result in English if translation fails
            
            # Store conversation history
            if user_id and user_id != 'anonymous':
                self.feedback_manager.record_interaction(user_id, query, result, lang, response_type)
            
            return {
                'response': result,
                'type': response_type,
                'lang': lang
            }
            
        except Exception as e:
            logger.error(f"Error processing query: {str(e)}")
            error_msg = "I apologize, but I encountered an error processing your request."
            if lang != 'en':
                try:
                    error_msg = GoogleTranslator(source='en', target=lang).translate(error_msg)
                except:
                    pass
            return {
                'response': error_msg,
                'type': 'error',
                'lang': lang
            }
    
    def is_search_query(self, query):
        search_indicators = ['what is', 'who is', 'where is', 'how to', 'latest', 'news about', 'search for', 'find']
        return any(indicator in query.lower() for indicator in search_indicators)
    
    def is_image_request(self, query):
        image_indicators = ['generate image', 'create image', 'show me an image', 'draw', 'picture of']
        return any(indicator in query.lower() for indicator in image_indicators)
    
    def generate_response(self, query, user_id):
        # Get conversation history for context
        context = ""
        if user_id and user_id != 'anonymous':
            history = self.feedback_manager.get_conversation_history(user_id, limit=5)
            if history:
                # Extract last few queries for context
                recent_queries = [row['query'] for row in history]
                context = " Based on our recent conversation, I'm trying to provide more relevant answers."
        
        query_lower = query.lower()
        
        # Response patterns
        responses = {
            'hello': ['Hello! How can I assist you today?', 'Hi there! How can I help?', 'Hello! What can I do for you?'],
            'how are you': ['I am functioning optimally, thank you for asking! How can I help you?', 
                           'I\'m doing great! Ready to assist you.', 'All systems are operational! How can I assist?'],
            'your name': ['My name is ChitBot, your personal AI assistant.', 
                         'I\'m ChitBot, your digital assistant.', 'You can call me ChitBot!'],
            'what can you do': ['I can answer questions, perform calculations, search the web, generate images, and more!',
                               'I can help with calculations, answer questions, search for information, and even create images based on your descriptions.'],
            'thank': ['You\'re welcome!', 'Happy to help!', 'Anytime!', 'Glad I could assist!'],
            'bye': ['Goodbye! Feel free to return if you have more questions.', 
                   'See you later!', 'Farewell! Have a great day.']
        }
        
        # Check for matching patterns
        for key in responses:
            if key in query_lower:
                return random.choice(responses[key]) + context
        
        # Default response if no match found
        default_responses = [
            "That's an interesting question. I'm still learning about that topic.",
            "I'm not sure about that yet. Could you try asking something else?",
            "I'm constantly improving, but I don't have information on that right now.",
            "That's beyond my current capabilities. Is there something else I can help with?"
        ]
        
        return random.choice(default_responses) + context

class Calculator:
    def is_math_expression(self, text):
        math_patterns = [
            r'\d+[\+\-\*\/\^]\d+',
            r'sin|cos|tan|log|sqrt|pi|e',
            r'[\d\s\(\)\+\-\*\/\^\.]+=',
            r'calculate|compute|solve|what is|how much is',
            r'\d+\s*\%'
        ]
        
        text = text.lower()
        return any(re.search(pattern, text) for pattern in math_patterns)

    def calculate(self, expression):
        try:
            expression = expression.lower().replace('what is', '').replace('calculate', '').replace('how much is', '').strip()
            
            if '%' in expression:
                return self._calculate_percentage(expression)
            
            expression = expression.replace('x', '*').replace('÷', '/').replace('^', '**')
            
            # Remove non-math characters but keep math operators and numbers
            math_expression = re.sub(r'[^\d\.\+\-\*\/\(\)\^]', '', expression)
            
            # Evaluate safely
            result = eval(math_expression, {'__builtins__': None}, {
                'sin': math.sin,
                'cos': math.cos,
                'tan': math.tan,
                'sqrt': math.sqrt,
                'log': math.log,
                'pi': math.pi,
                'e': math.e
            })
            
            return f"The result is {result}"
            
        except Exception as e:
            logger.error(f"Calculation error: {str(e)}")
            return "I couldn't calculate that. Please check your expression and try again."

    def _calculate_percentage(self, expression):
        try:
            match = re.search(r'(\d+)\s*\%\s*(of|off)\s*(\d+)', expression)
            if match:
                percentage = float(match.group(1))
                number = float(match.group(3))
                result = (percentage / 100) * number
                return f"{percentage}% of {number} is {result}"
            
            return "I can help with percentage calculations. Try something like 'What is 20% of 80?'"
        except:
            return "I couldn't calculate that percentage. Please check your expression."

class GoogleSearch:
    def search(self, query):
        # This would use Google's API in a real implementation
        # For now, return a placeholder response
        return f"I found information about '{query}' through Google. In a full implementation, I would display actual search results."

class ImageGenerator:
    def generate_image(self, prompt):
        try:
            # Create a larger canvas with a gradient background
            width, height = 800, 400
            img = Image.new('RGB', (width, height))
            
            # Create gradient background
            for y in range(height):
                r = int(73 + (y/height) * 50)  # Gradient from darker to lighter blue
                g = int(109 + (y/height) * 40)
                b = int(137 + (y/height) * 30)
                for x in range(width):
                    img.putpixel((x, y), (r, g, b))
            
            d = ImageDraw.Draw(img)
            
            # Try to load a better font with multiple fallbacks
            font_size = 28
            try:
                # Try different font names that might be available on the system
                font_names = ["arial.ttf", "Helvetica", "DejaVuSans.ttf", "FreeSans.ttf"]
                font = None
                for font_name in font_names:
                    try:
                        font = ImageFont.truetype(font_name, font_size)
                        break
                    except:
                        continue
                if font is None:
                    font = ImageFont.load_default()
            except:
                font = ImageFont.load_default()
            
            # Add a decorative border
            border_width = 10
            d.rectangle([0, 0, width-1, height-1], outline=(255, 255, 255), width=border_width)
            
            # Create a semi-transparent overlay for text background
            overlay = Image.new('RGBA', (width-40, height-40), (255, 255, 255, 128))
            img.paste(overlay, (20, 20), overlay)
            
            # Wrap text and center it
            wrapped_text = textwrap.fill(prompt, width=40)
            
            # Calculate text position to center it
            bbox = d.textbbox((0, 0), wrapped_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            text_x = (width - text_width) // 2
            text_y = (height - text_height) // 2
            
            # Draw text shadow for better visibility
            shadow_offset = 2
            d.text((text_x + shadow_offset, text_y + shadow_offset), wrapped_text, 
                  fill=(0, 0, 0, 128), font=font)
            
            # Draw main text
            d.text((text_x, text_y), wrapped_text, fill=(255, 255, 255), font=font)
            
            # Save image to bytes with better quality
            img_byte_arr = io.BytesIO()
            img.save(img_byte_arr, format='PNG', quality=95, optimize=True)
            img_byte_arr = img_byte_arr.getvalue()
            
            # Encode as base64 for HTML
            img_base64 = base64.b64encode(img_byte_arr).decode('utf-8')
            
            return f"data:image/png;base64,{img_base64}"
        
        except Exception as e:
            logger.error(f"Image generation error: {str(e)}")
            return "I couldn't generate an image at this time. Please try again later."

class FeedbackManager:
    def create_user(self, user_id):
        """Create a new user in the database"""
        try:
            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
                (user_id,)
            )
            db.commit()
            return True
        except Exception as e:
            logger.error(f"Error creating user: {str(e)}")
            return False
    
    def get_user(self, user_id):
        """Get user from database"""
        try:
            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                "SELECT * FROM users WHERE user_id = ?",
                (user_id,)
            )
            return cursor.fetchone()
        except Exception as e:
            logger.error(f"Error getting user: {str(e)}")
            return None
    
    def get_user_preferences(self, user_id):
        """Get user preferences from database"""
        try:
            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                "SELECT preference_key, preference_value FROM user_preferences WHERE user_id = ?",
                (user_id,)
            )
            rows = cursor.fetchall()
            return {row['preference_key']: row['preference_value'] for row in rows}
        except Exception as e:
            logger.error(f"Error getting user preferences: {str(e)}")
            return {}
    
    def set_user_preference(self, user_id, key, value):
        """Set a user preference"""
        try:
            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                """INSERT OR REPLACE INTO user_preferences (user_id, preference_key, preference_value, updated_at)
                   VALUES (?, ?, ?, datetime('now'))""",
                (user_id, key, value)
            )
            db.commit()
            return True
        except Exception as e:
            logger.error(f"Error setting user preference: {str(e)}")
            return False
    
    def record_interaction(self, user_id, query, response, lang, response_type):
        """Record user interaction in database"""
        try:
            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                """INSERT INTO conversations (user_id, query, response, response_type, language)
                   VALUES (?, ?, ?, ?, ?)""",
                (user_id, query, response, response_type, lang)
            )
            db.commit()
            return True
        except Exception as e:
            logger.error(f"Error recording interaction: {str(e)}")
            return False
    
    def get_conversation_history(self, user_id, limit=10):
        """Get conversation history for a user"""
        try:
            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                """SELECT query, response, response_type, language, created_at 
                   FROM conversations 
                   WHERE user_id = ? 
                   ORDER BY created_at DESC 
                   LIMIT ?""",
                (user_id, limit)
            )
            return cursor.fetchall()
        except Exception as e:
            logger.error(f"Error getting conversation history: {str(e)}")
            return []
    
    def record_feedback(self, user_id, rating, feedback_text):
        """Record user feedback"""
        try:
            db = get_db()
            cursor = db.cursor()
            cursor.execute(
                """INSERT INTO feedback (user_id, rating, feedback_text)
                   VALUES (?, ?, ?)""",
                (user_id, rating, feedback_text)
            )
            db.commit()
            return True
        except Exception as e:
            logger.error(f"Error recording feedback: {str(e)}")
            return False

# Initialize ChitBot
chitbot = ChitBotAI()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.get_json()
        query = data.get('message', '')
        user_id = data.get('user_id', 'anonymous')
        lang = data.get('lang', 'auto')
        
        response = chitbot.process_query(query, user_id, lang)
        return jsonify(response)
    
    except Exception as e:
        logger.error(f"Error in chat endpoint: {str(e)}")
        return jsonify({
            'response': 'Sorry, I encountered an error processing your message.',
            'type': 'error',
            'lang': 'en'
        })

@app.route('/api/feedback', methods=['POST'])
def receive_feedback():
    try:
        data = request.get_json()
        user_id = data.get('user_id', 'anonymous')
        feedback = data.get('feedback', '')
        rating = data.get('rating', 0)
        
        if user_id != 'anonymous':
            chitbot.feedback_manager.record_feedback(user_id, rating, feedback)
        
        logger.info(f"Received feedback from user {user_id}: {feedback} (Rating: {rating})")
        
        return jsonify({'status': 'success'})
    
    except Exception as e:
        logger.error(f"Error in feedback endpoint: {str(e)}")
        return jsonify({'status': 'error'})

@app.route('/api/user/preferences', methods=['POST'])
def set_preferences():
    try:
        data = request.get_json()
        user_id = data.get('user_id', 'anonymous')
        key = data.get('key')
        value = data.get('value')
        
        if user_id != 'anonymous' and key and value:
            chitbot.feedback_manager.set_user_preference(user_id, key, value)
            return jsonify({'status': 'success'})
        else:
            return jsonify({'status': 'error', 'message': 'Invalid parameters'})
    
    except Exception as e:
        logger.error(f"Error setting preferences: {str(e)}")
        return jsonify({'status': 'error'})

@app.route('/api/user/history', methods=['GET'])
def get_history():
    try:
        user_id = request.args.get('user_id', 'anonymous')
        limit = request.args.get('limit', 10, type=int)
        
        if user_id != 'anonymous':
            history = chitbot.feedback_manager.get_conversation_history(user_id, limit)
            history_list = [
                {
                    'query': row['query'],
                    'response': row['response'],
                    'type': row['response_type'],
                    'language': row['language'],
                    'timestamp': row['created_at']
                }
                for row in history
            ]
            return jsonify({'status': 'success', 'history': history_list})
        else:
            return jsonify({'status': 'error', 'message': 'User ID required'})
    
    except Exception as e:
        logger.error(f"Error getting history: {str(e)}")
        return jsonify({'status': 'error'})

if __name__ == '__main__':
    # Initialize database
    if not os.path.exists(DATABASE):
        init_db()
        print("Database initialized")
    
    app.run(debug=True, host='0.0.0.0', port=5000)