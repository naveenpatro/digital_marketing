"""
Flask Application Factory
"""
import os
import logging
from flask import Flask
from flask_migrate import Migrate
from app.models import db
from app.routes.web import web_bp
from app.routes.api import api_bp

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

migrate = Migrate()


def create_app(config=None):
    """
    Application factory pattern.
    Creates and configures the Flask application.

    Args:
        config: Optional configuration dictionary

    Returns:
        Configured Flask application
    """
    app = Flask(__name__)

    # Default configuration
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
        'DATABASE_URL',
        'sqlite:///marketing_os.db'
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # Override with custom config if provided
    if config:
        app.config.update(config)

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # Register blueprints
    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp)

    # Create database tables
    with app.app_context():
        db.create_all()
        logger.info("Database initialized")

    logger.info("Marketing OS application created successfully")

    return app
