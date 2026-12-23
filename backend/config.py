"""Configuration for Flask app and database"""
import os
from datetime import timedelta

class Config:
    """Base configuration"""
    # Flask
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    DEBUG = False
    TESTING = False
    
    # Database - SQLite
    DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'instance', 'cdss.db')
    SQLALCHEMY_DATABASE_URI = f'sqlite:///{DB_PATH}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ECHO = False
    
    # Demo account (one switch controls the login page section and sign-in)
    DEMO_MODE = os.environ.get('DEMO_MODE', '1').strip().lower() not in ('0', 'false', 'off', 'no')
    DEMO_USERNAME = os.environ.get('DEMO_USERNAME', 'doctor')
    DEMO_PASSWORD = os.environ.get('DEMO_PASSWORD', 'doctor123')

    # Session
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
    SESSION_COOKIE_HTTPONLY = True
    
    # ML Model
    MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'cdss_model.pkl')
    DATASET_PATH = os.path.join(os.path.dirname(__file__), '..', 'dataset', 'Final_Augmented_dataset_Diseases_and_Symptoms.csv')

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    SQLALCHEMY_ECHO = True

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    SESSION_COOKIE_SECURE = True

class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
