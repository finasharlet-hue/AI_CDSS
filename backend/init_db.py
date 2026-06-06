"""Initialize SQLite database using SQLAlchemy models"""
import os
import sys
from .app import create_app
from .models import db

def init_database():
    """Create database and tables based on app context"""
    try:
        app = create_app('default')
        with app.app_context():
            # This will create the database file in instance/cdss.db as per config
            # and create all tables defined in models.py
            db.drop_all()  # Clear existing data as requested (massive overhaul)
            db.create_all()
            
            print(f"Database initialized successfully!")
            print(f"Database URI: {app.config['SQLALCHEMY_DATABASE_URI']}")
            print(f"Tables created: {list(db.metadata.tables.keys())}")
        
    except Exception as e:
        print(f"✗ Error initializing database: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    # Add parent directory to path to allow running as script from backend folder
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    init_database()
