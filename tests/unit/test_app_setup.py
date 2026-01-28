"""
Unit tests for Flask application setup.
"""

import pytest
from app.main import create_app


class TestAppSetup:
    """Test Flask application initialization and configuration."""
    
    def test_app_creation(self):
        """Test that the Flask app can be created successfully."""
        app = create_app()
        assert app is not None
        assert app.name == 'app.main'
    
    def test_app_config(self):
        """Test that the app has correct configuration."""
        app = create_app()
        assert app.config['MAX_CONTENT_LENGTH'] == 16 * 1024 * 1024
        assert 'SECRET_KEY' in app.config
    
    def test_health_endpoint(self):
        """Test the health check endpoint."""
        app = create_app()
        client = app.test_client()
        
        response = client.get('/health')
        assert response.status_code == 200
        
        data = response.get_json()
        assert data['status'] == 'healthy'
        assert 'version' in data
    
    def test_root_endpoint(self):
        """Test the root endpoint."""
        app = create_app()
        client = app.test_client()
        
        response = client.get('/')
        assert response.status_code == 200
        assert b'NSE F&O Bhavcopy Processor' in response.data
