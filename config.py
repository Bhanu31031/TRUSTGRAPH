"""
Configuration settings for Fraud Detection System
"""
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    """Base configuration"""
    DEBUG = False
    TESTING = False
    
    # Database
    SQLALCHEMY_DATABASE_URI = os.getenv(
        'DATABASE_URL',
        'sqlite:///fraud_detection.db'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    JSON_SORT_KEYS = False
    
    # Fraud Detection Settings
    RISK_THRESHOLD_SOFT = 0.6  # Step-up verification
    RISK_THRESHOLD_HARD = 0.85  # Suspension
    
    # Graph Settings
    GRAPH_SIMILARITY_THRESHOLD = 0.7
    ANOMALY_WINDOW_DAYS = 30
    
    # Data Residency
    DATA_REGION = "IN"  # India
    GDPR_COMPLIANCE = True

class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    TESTING = False

class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    TESTING = False

class TestingConfig(Config):
    """Testing configuration"""
    DEBUG = True
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'

config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
