"""
Unit tests for Flask API endpoints.

Tests the upload, process, and status endpoints with various scenarios.
"""

import pytest
import json
from io import BytesIO
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import pandas as pd

from app.main import create_app, sessions, ProcessingSession


@pytest.fixture
def client():
    """Create test client."""
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client
    # Clear sessions after each test
    sessions.clear()


@pytest.fixture
def sample_txt_file():
    """Create sample .txt file for testing."""
    content = "RELIANCE\nTCS\nINFY\n"
    return (BytesIO(content.encode('utf-8')), 'symbols.txt')


@pytest.fixture
def sample_csv_file():
    """Create sample .csv file for testing."""
    content = "Symbol\nRELIANCE\nTCS\nINFY\n"
    return (BytesIO(content.encode('utf-8')), 'symbols.csv')


@pytest.fixture
def invalid_file():
    """Create invalid file for testing."""
    content = "RELIANCE\nTCS\n"
    return (BytesIO(content.encode('utf-8')), 'symbols.pdf')


@pytest.fixture
def empty_file():
    """Create empty file for testing."""
    content = ""
    return (BytesIO(content.encode('utf-8')), 'symbols.txt')


class TestUploadEndpoint:
    """Tests for POST /api/upload endpoint."""
    
    def test_upload_valid_txt_file(self, client, sample_txt_file):
        """Test uploading a valid .txt file."""
        file_obj, filename = sample_txt_file
        
        response = client.post(
            '/api/upload',
            data={'file': (file_obj, filename)},
            content_type='multipart/form-data'
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'session_id' in data
        assert data['symbol_count'] == 3
        assert 'symbols' in data
        assert 'RELIANCE' in data['symbols']
        assert 'TCS' in data['symbols']
        assert 'INFY' in data['symbols']
    
    def test_upload_valid_csv_file(self, client, sample_csv_file):
        """Test uploading a valid .csv file."""
        file_obj, filename = sample_csv_file
        
        response = client.post(
            '/api/upload',
            data={'file': (file_obj, filename)},
            content_type='multipart/form-data'
        )
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert 'session_id' in data
        assert data['symbol_count'] == 3
    
    def test_upload_invalid_file_format(self, client, invalid_file):
        """Test uploading a file with invalid format."""
        file_obj, filename = invalid_file
        
        response = client.post(
            '/api/upload',
            data={'file': (file_obj, filename)},
            content_type='multipart/form-data'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
        assert 'Invalid file format' in data['message']
    
    def test_upload_empty_file(self, client, empty_file):
        """Test uploading an empty file."""
        file_obj, filename = empty_file
        
        response = client.post(
            '/api/upload',
            data={'file': (file_obj, filename)},
            content_type='multipart/form-data'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
        assert 'empty' in data['message'].lower()
    
    def test_upload_no_file(self, client):
        """Test upload request without file."""
        response = client.post('/api/upload')
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
        assert 'file' in data['message'].lower()
    
    def test_upload_empty_filename(self, client):
        """Test upload with empty filename."""
        response = client.post(
            '/api/upload',
            data={'file': (BytesIO(b''), '')},
            content_type='multipart/form-data'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
    
    def test_upload_creates_session(self, client, sample_txt_file):
        """Test that upload creates a session in memory."""
        file_obj, filename = sample_txt_file
        
        response = client.post(
            '/api/upload',
            data={'file': (file_obj, filename)},
            content_type='multipart/form-data'
        )
        
        data = json.loads(response.data)
        session_id = data['session_id']
        
        # Verify session exists
        assert session_id in sessions
        session = sessions[session_id]
        assert session.status == "uploaded"
        assert len(session.symbols) == 3


class TestProcessEndpoint:
    """Tests for POST /api/process endpoint."""
    
    def test_process_missing_session_id(self, client):
        """Test process request without session_id."""
        response = client.post(
            '/api/process',
            data=json.dumps({}),
            content_type='application/json'
        )
        
        assert response.status_code == 400
        data = json.loads(response.data)
        assert 'error' in data
        assert 'session' in data['message'].lower()
    
    def test_process_invalid_session_id(self, client):
        """Test process request with non-existent session_id."""
        response = client.post(
            '/api/process',
            data=json.dumps({'session_id': 'invalid-session-id'}),
            content_type='application/json'
        )
        
        assert response.status_code == 404
        data = json.loads(response.data)
        assert 'error' in data
        assert 'not found' in data['message'].lower()
    
    @patch('app.main.BhavcopyFetcher')
    @patch('app.main.DataProcessor')
    @patch('app.main.ExcelGenerator')
    def test_process_success(self, mock_generator, mock_processor, mock_fetcher, client):
        """Test successful processing flow."""
        # Create a session
        session_id = 'test-session-id'
        session = ProcessingSession(
            session_id=session_id,
            symbols=['RELIANCE', 'TCS'],
            status='uploaded'
        )
        sessions[session_id] = session
        
        # Mock fetcher
        mock_fetcher_instance = Mock()
        mock_fetcher_instance.fetch_latest_available.return_value = (
            b'mock-zip-content',
            datetime(2024, 1, 15)
        )
        mock_fetcher.return_value = mock_fetcher_instance
        
        # Mock processor
        mock_processor_instance = Mock()
        mock_processor_instance.unzip_in_memory.return_value = 'mock-csv-content'
        
        # Create mock DataFrame
        mock_df = pd.DataFrame({
            'SYMBOL': ['RELIANCE', 'TCS'],
            'OPTION_TYP': ['CE', 'PE']
        })
        mock_processor_instance.parse_csv.return_value = mock_df
        mock_processor_instance.filter_by_symbols.return_value = mock_df
        
        calls_df = pd.DataFrame({'SYMBOL': ['RELIANCE'], 'OPTION_TYP': ['CE']})
        puts_df = pd.DataFrame({'SYMBOL': ['TCS'], 'OPTION_TYP': ['PE']})
        mock_processor_instance.separate_by_option_type.return_value = (calls_df, puts_df)
        mock_processor.return_value = mock_processor_instance
        
        # Mock generator
        mock_generator_instance = Mock()
        mock_excel_file = BytesIO(b'mock-excel-content')
        mock_generator_instance.create_workbook.return_value = mock_excel_file
        mock_generator.return_value = mock_generator_instance
        
        # Make request
        response = client.post(
            '/api/process',
            data=json.dumps({'session_id': session_id}),
            content_type='application/json'
        )
        
        # Verify response
        assert response.status_code == 200
        assert response.mimetype == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        
        # Verify session updated
        assert session.status == 'complete'
        assert session.bhavcopy_date == datetime(2024, 1, 15)
        assert session.calls_count == 1
        assert session.puts_count == 1
    
    @patch('app.main.BhavcopyFetcher')
    def test_process_fetch_error(self, mock_fetcher, client):
        """Test processing with fetch error."""
        from app.bhavcopy_fetcher import FetchError
        
        # Create a session
        session_id = 'test-session-id'
        session = ProcessingSession(
            session_id=session_id,
            symbols=['RELIANCE'],
            status='uploaded'
        )
        sessions[session_id] = session
        
        # Mock fetcher to raise error
        mock_fetcher_instance = Mock()
        mock_fetcher_instance.fetch_latest_available.side_effect = FetchError("NSE server unavailable")
        mock_fetcher.return_value = mock_fetcher_instance
        
        # Make request
        response = client.post(
            '/api/process',
            data=json.dumps({'session_id': session_id}),
            content_type='application/json'
        )
        
        # Verify error response
        assert response.status_code == 502
        data = json.loads(response.data)
        assert 'error' in data
        assert 'NSE server unavailable' in data['error']
        
        # Verify session updated
        assert session.status == 'error'
        assert session.error_message is not None
    
    @patch('app.main.BhavcopyFetcher')
    @patch('app.main.DataProcessor')
    def test_process_no_matching_data(self, mock_processor, mock_fetcher, client):
        """Test processing when no matching symbols found."""
        # Create a session
        session_id = 'test-session-id'
        session = ProcessingSession(
            session_id=session_id,
            symbols=['NONEXISTENT'],
            status='uploaded'
        )
        sessions[session_id] = session
        
        # Mock fetcher
        mock_fetcher_instance = Mock()
        mock_fetcher_instance.fetch_latest_available.return_value = (
            b'mock-zip-content',
            datetime(2024, 1, 15)
        )
        mock_fetcher.return_value = mock_fetcher_instance
        
        # Mock processor to return empty DataFrame
        mock_processor_instance = Mock()
        mock_processor_instance.unzip_in_memory.return_value = 'mock-csv-content'
        mock_processor_instance.parse_csv.return_value = pd.DataFrame()
        mock_processor_instance.filter_by_symbols.return_value = pd.DataFrame()
        mock_processor.return_value = mock_processor_instance
        
        # Make request
        response = client.post(
            '/api/process',
            data=json.dumps({'session_id': session_id}),
            content_type='application/json'
        )
        
        # Verify error response
        assert response.status_code == 422
        data = json.loads(response.data)
        assert 'error' in data
        assert 'No data found' in data['error']


class TestStatusEndpoint:
    """Tests for GET /api/status/<session_id> endpoint."""
    
    def test_status_invalid_session(self, client):
        """Test status check for non-existent session."""
        response = client.get('/api/status/invalid-session-id')
        
        assert response.status_code == 404
        data = json.loads(response.data)
        assert 'error' in data
        assert 'not found' in data['message'].lower()
    
    def test_status_uploaded(self, client):
        """Test status check for uploaded session."""
        session_id = 'test-session-id'
        session = ProcessingSession(
            session_id=session_id,
            symbols=['RELIANCE', 'TCS'],
            status='uploaded'
        )
        sessions[session_id] = session
        
        response = client.get(f'/api/status/{session_id}')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'uploaded'
        assert data['symbol_count'] == 2
        assert 'Ready to process' in data['message']
    
    def test_status_processing(self, client):
        """Test status check for processing session."""
        session_id = 'test-session-id'
        session = ProcessingSession(
            session_id=session_id,
            symbols=['RELIANCE'],
            status='processing'
        )
        sessions[session_id] = session
        
        response = client.get(f'/api/status/{session_id}')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'processing'
        assert 'Processing' in data['message']
    
    def test_status_complete(self, client):
        """Test status check for completed session."""
        session_id = 'test-session-id'
        session = ProcessingSession(
            session_id=session_id,
            symbols=['RELIANCE'],
            status='complete',
            bhavcopy_date=datetime(2024, 1, 15),
            calls_count=10,
            puts_count=8
        )
        sessions[session_id] = session
        
        response = client.get(f'/api/status/{session_id}')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'complete'
        assert data['bhavcopy_date'] == '2024-01-15'
        assert data['calls_count'] == 10
        assert data['puts_count'] == 8
        assert 'complete' in data['message'].lower()
    
    def test_status_error(self, client):
        """Test status check for error session."""
        session_id = 'test-session-id'
        session = ProcessingSession(
            session_id=session_id,
            symbols=['RELIANCE'],
            status='error',
            error_message='Test error message'
        )
        sessions[session_id] = session
        
        response = client.get(f'/api/status/{session_id}')
        
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'error'
        assert data['error'] == 'Test error message'
        assert data['message'] == 'Test error message'


class TestCORSHeaders:
    """Tests for CORS configuration."""
    
    def test_cors_preflight_upload(self, client):
        """Test CORS preflight for upload endpoint."""
        response = client.options('/api/upload')
        assert response.status_code == 204
    
    def test_cors_preflight_process(self, client):
        """Test CORS preflight for process endpoint."""
        response = client.options('/api/process')
        assert response.status_code == 204
    
    def test_cors_preflight_status(self, client):
        """Test CORS preflight for status endpoint."""
        response = client.options('/api/status/test-id')
        assert response.status_code == 204


class TestHealthEndpoints:
    """Tests for health check endpoints."""
    
    def test_root_endpoint(self, client):
        """Test root endpoint."""
        response = client.get('/')
        assert response.status_code == 200
        # Now serves HTML template instead of plain text
        assert b'NSE F&O Bhavcopy Processor' in response.data
    
    def test_health_endpoint(self, client):
        """Test health check endpoint."""
        response = client.get('/health')
        assert response.status_code == 200
        data = json.loads(response.data)
        assert data['status'] == 'healthy'
        assert 'version' in data
