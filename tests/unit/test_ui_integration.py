"""
Integration tests for UI and API workflow.

Tests the complete workflow from file upload to download.
Requirements: 5.3, 5.4, 5.5
"""

import pytest
import json
from io import BytesIO
from unittest.mock import Mock, patch
from datetime import datetime
import pandas as pd

from app.main import create_app, sessions


@pytest.fixture
def client():
    """Create test client."""
    app = create_app()
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client
    sessions.clear()


@pytest.fixture
def sample_symbols():
    """Sample symbol file content."""
    return "RELIANCE\nTCS\nINFY\nHDFCBANK\nSBIN"


@pytest.fixture
def mock_bhavcopy_data():
    """Mock Bhavcopy CSV data."""
    csv_data = """INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,OPEN_INT,CHG_IN_OI
OPTSTK,RELIANCE,30-JAN-2025,2800.00,CE,45.50,48.00,44.00,47.00,46.50,1000,4650.00,50000,5000
OPTSTK,RELIANCE,30-JAN-2025,2800.00,PE,35.00,37.00,33.00,36.00,35.50,800,2840.00,40000,3000
OPTSTK,TCS,30-JAN-2025,3500.00,CE,55.00,58.00,54.00,57.00,56.50,500,2825.00,25000,2000
OPTSTK,TCS,30-JAN-2025,3500.00,PE,42.00,45.00,40.00,44.00,43.50,600,2610.00,30000,2500
OPTSTK,INFY,30-JAN-2025,1500.00,CE,25.00,27.00,24.00,26.00,25.50,1200,3060.00,60000,4000
OPTSTK,INFY,30-JAN-2025,1500.00,PE,18.00,20.00,17.00,19.00,18.50,1000,1850.00,50000,3500
"""
    return csv_data


class TestUIWorkflow:
    """Test complete UI workflow."""
    
    def test_complete_workflow_success(self, client, sample_symbols, mock_bhavcopy_data):
        """
        Test complete workflow: upload -> process -> download.
        
        Requirements:
            - 5.3: Progress indication during processing
            - 5.4: Download button on completion
        """
        # Step 1: Upload symbols
        data = {
            'file': (BytesIO(sample_symbols.encode()), 'symbols.txt')
        }
        
        response = client.post('/api/upload', 
                              data=data,
                              content_type='multipart/form-data')
        
        assert response.status_code == 200
        upload_data = json.loads(response.data)
        assert 'session_id' in upload_data
        assert upload_data['symbol_count'] == 5
        
        session_id = upload_data['session_id']
        
        # Step 2: Check status after upload
        response = client.get(f'/api/status/{session_id}')
        assert response.status_code == 200
        status_data = json.loads(response.data)
        assert status_data['status'] == 'uploaded'
        assert status_data['message'] == 'Ready to process'
        
        # Step 3: Process with mocked components
        with patch('app.main.BhavcopyFetcher') as mock_fetcher_class, \
             patch('app.main.DataProcessor') as mock_processor_class, \
             patch('app.main.ExcelGenerator') as mock_generator_class:
            
            # Mock fetcher
            mock_fetcher = Mock()
            mock_fetcher.fetch_latest_available.return_value = (
                b'mock_zip_content',
                datetime(2025, 1, 15)
            )
            mock_fetcher_class.return_value = mock_fetcher
            
            # Mock processor
            mock_processor = Mock()
            mock_processor.unzip_in_memory.return_value = mock_bhavcopy_data
            
            # Create mock DataFrame
            df = pd.read_csv(BytesIO(mock_bhavcopy_data.encode()))
            mock_processor.parse_csv.return_value = df
            
            # Filter to only uploaded symbols
            filtered_df = df[df['SYMBOL'].isin(['RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'SBIN'])]
            mock_processor.filter_by_symbols.return_value = filtered_df
            
            # Separate by option type
            calls_df = filtered_df[filtered_df['OPTION_TYP'] == 'CE']
            puts_df = filtered_df[filtered_df['OPTION_TYP'] == 'PE']
            mock_processor.separate_by_option_type.return_value = (calls_df, puts_df)
            mock_processor_class.return_value = mock_processor
            
            # Mock generator
            mock_generator = Mock()
            mock_excel = BytesIO(b'mock_excel_content')
            mock_generator.create_workbook.return_value = mock_excel
            mock_generator_class.return_value = mock_generator
            
            # Process
            response = client.post('/api/process',
                                  data=json.dumps({'session_id': session_id}),
                                  content_type='application/json')
            
            assert response.status_code == 200
            assert response.mimetype == 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            
            # Verify Content-Disposition header
            content_disposition = response.headers.get('Content-Disposition')
            assert content_disposition is not None
            assert 'attachment' in content_disposition
            assert 'bhavcopy_filtered' in content_disposition
        
        # Step 4: Check status after processing
        response = client.get(f'/api/status/{session_id}')
        assert response.status_code == 200
        status_data = json.loads(response.data)
        assert status_data['status'] == 'complete'
        assert status_data['message'] == 'Processing complete'
        assert 'bhavcopy_date' in status_data
        assert status_data['bhavcopy_date'] == '2025-01-15'
        assert status_data['calls_count'] == 3
        assert status_data['puts_count'] == 3
    
    def test_workflow_with_error_handling(self, client, sample_symbols):
        """
        Test workflow with error handling.
        
        Requirements:
            - 5.5: Display error messages
        """
        # Upload symbols
        data = {
            'file': (BytesIO(sample_symbols.encode()), 'symbols.txt')
        }
        
        response = client.post('/api/upload',
                              data=data,
                              content_type='multipart/form-data')
        
        assert response.status_code == 200
        upload_data = json.loads(response.data)
        session_id = upload_data['session_id']
        
        # Process with fetch error
        with patch('app.main.BhavcopyFetcher') as mock_fetcher_class:
            from app.bhavcopy_fetcher import FetchError
            
            mock_fetcher = Mock()
            mock_fetcher.fetch_latest_available.side_effect = FetchError("NSE server unavailable")
            mock_fetcher_class.return_value = mock_fetcher
            
            response = client.post('/api/process',
                                  data=json.dumps({'session_id': session_id}),
                                  content_type='application/json')
            
            assert response.status_code == 502
            error_data = json.loads(response.data)
            assert 'error' in error_data
            assert 'message' in error_data
            assert 'NSE server unavailable' in error_data['message']
        
        # Check error status
        response = client.get(f'/api/status/{session_id}')
        assert response.status_code == 200
        status_data = json.loads(response.data)
        assert status_data['status'] == 'error'
        assert 'NSE server unavailable' in status_data['message']
    
    def test_workflow_no_matching_data(self, client, sample_symbols):
        """
        Test workflow when no matching data is found.
        
        Requirements:
            - 5.5: Display error messages
            - 8.4: Display warning when no matching symbols found
        """
        # Upload symbols
        data = {
            'file': (BytesIO(sample_symbols.encode()), 'symbols.txt')
        }
        
        response = client.post('/api/upload',
                              data=data,
                              content_type='multipart/form-data')
        
        assert response.status_code == 200
        upload_data = json.loads(response.data)
        session_id = upload_data['session_id']
        
        # Process with no matching data
        with patch('app.main.BhavcopyFetcher') as mock_fetcher_class, \
             patch('app.main.DataProcessor') as mock_processor_class:
            
            mock_fetcher = Mock()
            mock_fetcher.fetch_latest_available.return_value = (
                b'mock_zip_content',
                datetime(2025, 1, 15)
            )
            mock_fetcher_class.return_value = mock_fetcher
            
            mock_processor = Mock()
            mock_processor.unzip_in_memory.return_value = "mock_csv"
            
            # Return empty DataFrame
            empty_df = pd.DataFrame()
            mock_processor.parse_csv.return_value = pd.DataFrame(columns=['SYMBOL', 'OPTION_TYP'])
            mock_processor.filter_by_symbols.return_value = empty_df
            mock_processor_class.return_value = mock_processor
            
            response = client.post('/api/process',
                                  data=json.dumps({'session_id': session_id}),
                                  content_type='application/json')
            
            assert response.status_code == 422
            error_data = json.loads(response.data)
            assert 'No matching data found' in error_data['message']
    
    def test_invalid_file_upload(self, client):
        """
        Test upload with invalid file.
        
        Requirements:
            - 5.5: Display error messages
            - 1.4: Reject invalid file formats
        """
        # Try to upload invalid file format
        data = {
            'file': (BytesIO(b'test content'), 'test.pdf')
        }
        
        response = client.post('/api/upload',
                              data=data,
                              content_type='multipart/form-data')
        
        assert response.status_code == 400
        error_data = json.loads(response.data)
        assert 'error' in error_data
        assert 'message' in error_data
    
    def test_process_without_upload(self, client):
        """
        Test process without uploading file first.
        
        Requirements:
            - 5.5: Display error messages
        """
        # Try to process with invalid session
        response = client.post('/api/process',
                              data=json.dumps({'session_id': 'invalid-session-id'}),
                              content_type='application/json')
        
        assert response.status_code == 404
        error_data = json.loads(response.data)
        assert 'Session not found' in error_data['message']
    
    def test_status_polling(self, client, sample_symbols):
        """
        Test status polling during processing.
        
        Requirements:
            - 5.3: Poll status endpoint for long-running operations
        """
        # Upload symbols
        data = {
            'file': (BytesIO(sample_symbols.encode()), 'symbols.txt')
        }
        
        response = client.post('/api/upload',
                              data=data,
                              content_type='multipart/form-data')
        
        assert response.status_code == 200
        upload_data = json.loads(response.data)
        session_id = upload_data['session_id']
        
        # Check initial status
        response = client.get(f'/api/status/{session_id}')
        assert response.status_code == 200
        status_data = json.loads(response.data)
        assert status_data['status'] == 'uploaded'
        assert status_data['symbol_count'] == 5
        
        # Manually update session status to processing
        from app.main import sessions
        sessions[session_id].status = 'processing'
        
        # Check processing status
        response = client.get(f'/api/status/{session_id}')
        assert response.status_code == 200
        status_data = json.loads(response.data)
        assert status_data['status'] == 'processing'
        assert 'Processing' in status_data['message']


class TestHTMLTemplate:
    """Test HTML template rendering."""
    
    def test_index_page_loads(self, client):
        """
        Test that index page loads correctly.
        
        Requirements:
            - 5.1: Display file upload component
            - 5.2: Display process button
        """
        response = client.get('/')
        assert response.status_code == 200
        
        # Check for key UI elements
        html = response.data.decode('utf-8')
        assert 'NSE F&O Bhavcopy Processor' in html
        assert 'fileInput' in html
        assert 'uploadButton' in html
        assert 'processButton' in html
        assert 'downloadButton' in html
        assert 'progressIndicator' in html
        assert 'errorDisplay' in html
        
        # Check for JavaScript file
        assert 'script.js' in html
        
        # Check for CSS file
        assert 'style.css' in html
