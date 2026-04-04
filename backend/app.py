"""Flask application factory and main entry point"""
import os
import logging
from flask import Flask, jsonify, render_template, send_from_directory
from flask_cors import CORS
from .config import config
from .models import db, Patient, Diagnosis, Treatment
from .ml_engine import init_engine
from .routes import patients_bp, diagnosis_bp

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_app(config_name='development'):
    """Application factory function"""
    
    # Create Flask app
    app = Flask(__name__, 
                template_folder='../frontend',
                static_folder='../frontend')
    
    # Load configuration
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    db.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # Create database tables
    with app.app_context():
        db.create_all()
        logger.info("Database tables created")
        
        # Initialize ML engine
        init_engine(app)
        logger.info("ML engine initialized")
    
    # Register blueprints
    app.register_blueprint(patients_bp)
    app.register_blueprint(diagnosis_bp)
    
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
            'backend': 'Flask + PostgreSQL'
        }), 200
    
    # Serve frontend
    @app.route('/', methods=['GET'])
    def index():
        return render_template('index.html')
    
    @app.route('/<path:filename>', methods=['GET'])
    def serve_static(filename):
        return send_from_directory('../frontend', filename)
    
    logger.info(f"Flask app created with config: {config_name}")
    return app

if __name__ == '__main__':
    config_env = os.environ.get('FLASK_ENV', 'development')
    app = create_app(config_env)
    
    debug = config_env == 'development'
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=debug,
        use_reloader=debug
    )
