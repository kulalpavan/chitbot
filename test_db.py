from chitapp import create_app, db
from chitapp.models import User
import sys

def main():
    print("Creating app...", file=sys.stderr)
    app = create_app()
    
    print("Loading config...", file=sys.stderr)
    app.config.from_object('config.DevelopmentConfig')
    
    print("Setting up database...", file=sys.stderr)
    with app.app_context():
        db.create_all()
        user = db.session.execute(
            db.select(User).filter_by(email='test@example.com')
        ).scalar_one_or_none()
        
        print('Found user:', user.email if user else None, file=sys.stderr)

if __name__ == '__main__':
    main()
