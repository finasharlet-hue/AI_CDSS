"""Flask application factory and main entry point"""
import os
import logging
from flask import Flask, jsonify, render_template, send_from_directory
from flask_cors import CORS
from .config import config
from .models import db, Patient, Diagnosis, Treatment
from .ml_engine import init_engine
from .rag_integration import warmup_rag
from .routes import auth_bp, patients_bp, diagnosis_bp, reports_bp

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_app(config_name='development'):
    """Application factory function"""
    
    # Get paths relative to this file's location
    basedir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    frontend_path = os.path.join(basedir, 'frontend')
    
    # Create Flask app with static files configuration
    app = Flask(__name__, 
                template_folder=frontend_path,
                static_folder=frontend_path,
                static_url_path='')
    
    # Load configuration
    app.config.from_object(config[config_name])

    # Make sure the instance folder exists for SQLite
    os.makedirs(os.path.join(basedir, 'instance'), exist_ok=True)
    
    # Initialize extensions
    db.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # Create database tables
    with app.app_context():
        db.create_all()
        logger.info("Database tables created")
        
        # Skip ML initialization if requested (for faster setup)
        if not os.environ.get('SKIP_ML_INIT'):
            # Initialize ML engine
            init_engine(app)
            logger.info("ML engine initialized")
            
            # Warmup RAG
            warmup_rag()
            logger.info("RAG warmup complete")
    
    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(patients_bp)
    app.register_blueprint(diagnosis_bp)
    app.register_blueprint(reports_bp)

    @app.context_processor
    def inject_demo_settings():
        """Expose the demo account settings to templates."""
        return {
            'demo_mode': bool(app.config.get('DEMO_MODE', True)),
            'demo_username': app.config.get('DEMO_USERNAME', 'doctor'),
            'demo_password': app.config.get('DEMO_PASSWORD', 'doctor123'),
        }
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Not found'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Internal server error: {error}")
        return jsonify({'error': 'Internal server error'}), 500
    
    # Database initialization
    with app.app_context():
        db.create_all()
        logger.info("Database initialized")
    
    # API Health check
    @app.route('/api/health', methods=['GET'])
    def health_check():
        return jsonify({
            'status':  'healthy',
            'app': 'AI Clinical Decision Support System',
            'version': '2.0',
            'backend': 'Flask + SQLite'
        }), 200
    
    # Serve frontend
    @app.route('/', methods=['GET'])
    def index():
        # Serve login page by default
        return render_template('login.html')
    
    @app.route('/login', methods=['GET'])
    def login_page():
        return render_template('login.html')
    
    @app.route('/login.html', methods=['GET'])
    def login_html():
        return render_template('login.html')
    
    @app.route('/app/', methods=['GET'])
    def app_dashboard():
        return render_template('index.html')
    
    @app.route('/dashboard', methods=['GET'])
    def dashboard():
        return render_template('index.html')
    
    @app.route('/admin/', methods=['GET'])
    def admin_dashboard():
        return render_template('admin.html')
    
    logger.info(f"Flask app created with config: {config_name}")
    return app

if __name__ == '__main__':
    config_env = os.environ.get('FLASK_ENV', 'development')
    app = create_app(config_env)
    
    debug = config_env == 'development'
    # Disable reloader because it causes Qdrant lock issues with local DBs
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=debug,
        use_reloader=False
    )
