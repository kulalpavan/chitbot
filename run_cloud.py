"""Cloud-ready version of ChitBot"""
import os
from flask import Flask
from chitapp import create_app
from chitapp.cloud_config import CLOUD_SETTINGS, CLEANUP_SETTINGS
from chitapp.models import db, Conversation
from datetime import datetime, timedelta
import logging
from logging.handlers import RotatingFileHandler

def setup_logging(app):
    """Set up rotating log handlers to manage storage"""
    if not os.path.exists('logs'):
        os.makedirs('logs')
        
    # Set up rotating file handler
    file_handler = RotatingFileHandler(
        'logs/chitbot.log',
        maxBytes=CLOUD_SETTINGS['MAX_LOG_SIZE'],
        backupCount=CLOUD_SETTINGS['MAX_LOG_FILES']
    )
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
    ))
    file_handler.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)
    app.logger.info('ChitBot startup')

def cleanup_database():
    """Periodic database cleanup to manage storage"""
    with app.app_context():
        # Delete old conversations
        cutoff_date = datetime.utcnow() - timedelta(days=CLEANUP_SETTINGS['MAX_CONVERSATION_AGE'])
        old_convs = Conversation.query.filter(Conversation.created_at < cutoff_date)
        count = old_convs.delete(synchronize_session=False)
        db.session.commit()
        app.logger.info(f'Deleted {count} old conversations')
        
        # Keep only latest N conversations per user
        from sqlalchemy import func
        users = db.session.query(Conversation.user_id).distinct().all()
        for (user_id,) in users:
            conv_count = Conversation.query.filter_by(user_id=user_id).count()
            if conv_count > CLEANUP_SETTINGS['MAX_CONVERSATIONS_PER_USER']:
                # Get IDs of conversations to keep
                keep_ids = db.session.query(Conversation.id).filter_by(
                    user_id=user_id
                ).order_by(
                    Conversation.created_at.desc()
                ).limit(CLEANUP_SETTINGS['MAX_CONVERSATIONS_PER_USER']).all()
                
                # Delete excess conversations
                Conversation.query.filter_by(user_id=user_id).filter(
                    ~Conversation.id.in_([id[0] for id in keep_ids])
                ).delete(synchronize_session=False)
                db.session.commit()

def run_cloud():
    """Run the application in cloud mode"""
    import threading
    import time
    
    # Set up cleanup thread
    def cleanup_thread():
        while True:
            cleanup_database()
            time.sleep(CLOUD_SETTINGS['CLEAN_INTERVAL'])
    
    # Start cleanup thread
    cleanup = threading.Thread(target=cleanup_thread, daemon=True)
    cleanup.start()
    
    # Get port from environment (cloud platforms set this)
    port = int(os.environ.get('PORT', CLOUD_SETTINGS['PORT']))
    
    # Run the app
    app.run(
        host=CLOUD_SETTINGS['HOST'],
        port=port,
        debug=False  # Disable debug mode in cloud
    )

if __name__ == '__main__':
    app = create_app()
    setup_logging(app)
    
    if os.environ.get('STORAGE_TYPE', CLOUD_SETTINGS['STORAGE_TYPE']) == 'cloud':
        run_cloud()
    else:
        # Local development mode
        app.run(debug=True)
