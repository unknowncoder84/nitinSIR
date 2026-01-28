"""
Unit tests for BhavcopyFetcher component.

Tests URL construction, request headers, retry logic, and fallback behavior.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import requests
from app.bhavcopy_fetcher import BhavcopyFetcher, FetchError


class TestBhavcopyFetcher:
    """Test suite for BhavcopyFetcher class."""
    
    def test_construct_url_basic(self):
        """Test URL construction with a basic date."""
        fetcher = BhavcopyFetcher()
        date = datetime(2024, 1, 15)
        url = fetcher.construct_url(date)
        
        expected = "https://nsearchives.nseindia.com/content/fo/fo15JAN2024bhav.csv.zip"
        assert url == expected
    
    def test_construct_url_single_digit_day(self):
        """Test URL construction with single-digit day (should be zero-padded)."""
        fetcher = BhavcopyFetcher()
        date = datetime(2024, 3, 5)
        url = fetcher.construct_url(date)
        
        expected = "https://nsearchives.nseindia.com/content/fo/fo05MAR2024bhav.csv.zip"
        assert url == expected
    
    def test_construct_url_all_months(self):
        """Test URL construction for all months."""
        fetcher = BhavcopyFetcher()
        expected_months = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN',
                          'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
        
        for month_num, month_abbr in enumerate(expected_months, start=1):
            date = datetime(2024, month_num, 15)
            url = fetcher.construct_url(date)
            assert month_abbr in url
            assert f"15{month_abbr}2024" in url
    
    def test_construct_url_year_boundary(self):
        """Test URL construction at year boundary."""
        fetcher = BhavcopyFetcher()
        date = datetime(2023, 12, 31)
        url = fetcher.construct_url(date)
        
        expected = "https://nsearchives.nseindia.com/content/fo/fo31DEC2023bhav.csv.zip"
        assert url == expected
    
    def test_get_request_headers_contains_user_agent(self):
        """Test that request headers include Chrome User-Agent."""
        fetcher = BhavcopyFetcher()
        headers = fetcher.get_request_headers()
        
        assert 'User-Agent' in headers
        assert 'Chrome' in headers['User-Agent']
        assert 'Mozilla' in headers['User-Agent']
    
    def test_get_request_headers_contains_referer(self):
        """Test that request headers include Referer."""
        fetcher = BhavcopyFetcher()
        headers = fetcher.get_request_headers()
        
        assert 'Referer' in headers
        assert 'nseindia.com' in headers['Referer']
    
    def test_get_request_headers_contains_accept(self):
        """Test that request headers include Accept."""
        fetcher = BhavcopyFetcher()
        headers = fetcher.get_request_headers()
        
        assert 'Accept' in headers
        assert 'text/html' in headers['Accept']
    
    @patch('app.bhavcopy_fetcher.requests.Session')
    def test_fetch_bhavcopy_success(self, mock_session_class):
        """Test successful Bhavcopy fetch on first attempt."""
        # Setup mock
        mock_session = Mock()
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.content = b'fake zip content'
        mock_response.headers = {'Content-Type': 'application/zip'}
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session
        
        # Test
        fetcher = BhavcopyFetcher()
        date = datetime(2024, 1, 15)
        content = fetcher.fetch_bhavcopy(date)
        
        # Verify
        assert content == b'fake zip content'
        assert mock_session.get.call_count == 1
    
    @patch('app.bhavcopy_fetcher.requests.Session')
    def test_fetch_bhavcopy_404_error(self, mock_session_class):
        """Test that 404 error raises FetchError without retry."""
        # Setup mock
        mock_session = Mock()
        mock_response = Mock()
        mock_response.status_code = 404
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session
        
        # Test
        fetcher = BhavcopyFetcher()
        date = datetime(2024, 1, 15)
        
        with pytest.raises(FetchError) as exc_info:
            fetcher.fetch_bhavcopy(date)
        
        assert "not available" in str(exc_info.value).lower()
        # Should not retry on 404
        assert mock_session.get.call_count == 1
    
    @patch('app.bhavcopy_fetcher.requests.Session')
    def test_fetch_bhavcopy_403_error(self, mock_session_class):
        """Test that 403 error raises FetchError without retry."""
        # Setup mock
        mock_session = Mock()
        mock_response = Mock()
        mock_response.status_code = 403
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session
        
        # Test
        fetcher = BhavcopyFetcher()
        date = datetime(2024, 1, 15)
        
        with pytest.raises(FetchError) as exc_info:
            fetcher.fetch_bhavcopy(date)
        
        assert "403" in str(exc_info.value)
        # Should not retry on 403
        assert mock_session.get.call_count == 1
    
    @patch('app.bhavcopy_fetcher.time.sleep')
    @patch('app.bhavcopy_fetcher.requests.Session')
    def test_fetch_bhavcopy_retry_on_500(self, mock_session_class, mock_sleep):
        """Test retry logic on 500 error with exponential backoff."""
        # Setup mock - fail twice, succeed on third attempt
        mock_session = Mock()
        mock_response_fail = Mock()
        mock_response_fail.status_code = 500
        mock_response_success = Mock()
        mock_response_success.status_code = 200
        mock_response_success.content = b'success content'
        mock_response_success.headers = {}
        
        mock_session.get.side_effect = [
            mock_response_fail,
            mock_response_fail,
            mock_response_success
        ]
        mock_session_class.return_value = mock_session
        
        # Test
        fetcher = BhavcopyFetcher()
        date = datetime(2024, 1, 15)
        content = fetcher.fetch_bhavcopy(date, max_retries=3)
        
        # Verify
        assert content == b'success content'
        assert mock_session.get.call_count == 3
        
        # Verify exponential backoff: 1s, 2s
        assert mock_sleep.call_count == 2
        mock_sleep.assert_any_call(1)  # First retry delay
        mock_sleep.assert_any_call(2)  # Second retry delay
    
    @patch('app.bhavcopy_fetcher.time.sleep')
    @patch('app.bhavcopy_fetcher.requests.Session')
    def test_fetch_bhavcopy_all_retries_fail(self, mock_session_class, mock_sleep):
        """Test that FetchError is raised when all retries fail."""
        # Setup mock - all attempts fail
        mock_session = Mock()
        mock_response = Mock()
        mock_response.status_code = 500
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session
        
        # Test
        fetcher = BhavcopyFetcher()
        date = datetime(2024, 1, 15)
        
        with pytest.raises(FetchError) as exc_info:
            fetcher.fetch_bhavcopy(date, max_retries=3)
        
        assert "after 3 attempts" in str(exc_info.value).lower()
        assert mock_session.get.call_count == 3
        
        # Verify exponential backoff: 1s, 2s, 4s (but only 2 sleeps for 3 attempts)
        assert mock_sleep.call_count == 2
    
    @patch('app.bhavcopy_fetcher.time.sleep')
    @patch('app.bhavcopy_fetcher.requests.Session')
    def test_fetch_bhavcopy_timeout_retry(self, mock_session_class, mock_sleep):
        """Test retry on timeout error."""
        # Setup mock - timeout then success
        mock_session = Mock()
        mock_session.get.side_effect = [
            requests.exceptions.Timeout("Connection timeout"),
            Mock(status_code=200, content=b'success', headers={})
        ]
        mock_session_class.return_value = mock_session
        
        # Test
        fetcher = BhavcopyFetcher()
        date = datetime(2024, 1, 15)
        content = fetcher.fetch_bhavcopy(date, max_retries=3)
        
        # Verify
        assert content == b'success'
        assert mock_session.get.call_count == 2
        assert mock_sleep.call_count == 1
        mock_sleep.assert_called_with(1)  # First retry delay
    
    @patch('app.bhavcopy_fetcher.BhavcopyFetcher.fetch_bhavcopy')
    def test_fetch_latest_available_first_day(self, mock_fetch):
        """Test fetch_latest_available succeeds on first day."""
        # Setup mock
        mock_fetch.return_value = b'bhavcopy content'
        
        # Test
        fetcher = BhavcopyFetcher()
        start_date = datetime(2024, 1, 15)
        content, actual_date = fetcher.fetch_latest_available(start_date)
        
        # Verify
        assert content == b'bhavcopy content'
        assert actual_date == start_date
        assert mock_fetch.call_count == 1
    
    @patch('app.bhavcopy_fetcher.BhavcopyFetcher.fetch_bhavcopy')
    def test_fetch_latest_available_fallback_to_previous_day(self, mock_fetch):
        """Test fetch_latest_available falls back to previous day."""
        # Setup mock - fail first day, succeed second day
        mock_fetch.side_effect = [
            FetchError("Not found"),
            b'bhavcopy content'
        ]
        
        # Test
        fetcher = BhavcopyFetcher()
        start_date = datetime(2024, 1, 15)
        content, actual_date = fetcher.fetch_latest_available(start_date)
        
        # Verify
        assert content == b'bhavcopy content'
        expected_date = start_date - timedelta(days=1)
        assert actual_date == expected_date
        assert mock_fetch.call_count == 2
    
    @patch('app.bhavcopy_fetcher.BhavcopyFetcher.fetch_bhavcopy')
    def test_fetch_latest_available_fallback_7_days(self, mock_fetch):
        """Test fetch_latest_available tries up to 7 days back."""
        # Setup mock - fail 7 times, succeed on 8th (7 days back)
        mock_fetch.side_effect = [
            FetchError("Not found"),
            FetchError("Not found"),
            FetchError("Not found"),
            FetchError("Not found"),
            FetchError("Not found"),
            FetchError("Not found"),
            FetchError("Not found"),
            b'bhavcopy content'
        ]
        
        # Test
        fetcher = BhavcopyFetcher()
        start_date = datetime(2024, 1, 15)
        content, actual_date = fetcher.fetch_latest_available(start_date, max_days_back=7)
        
        # Verify
        assert content == b'bhavcopy content'
        expected_date = start_date - timedelta(days=7)
        assert actual_date == expected_date
        assert mock_fetch.call_count == 8  # 0 to 7 days back = 8 attempts
    
    @patch('app.bhavcopy_fetcher.BhavcopyFetcher.fetch_bhavcopy')
    def test_fetch_latest_available_all_fail(self, mock_fetch):
        """Test fetch_latest_available raises error when all days fail."""
        # Setup mock - all attempts fail
        mock_fetch.side_effect = FetchError("Not found")
        
        # Test
        fetcher = BhavcopyFetcher()
        start_date = datetime(2024, 1, 15)
        
        with pytest.raises(FetchError) as exc_info:
            fetcher.fetch_latest_available(start_date, max_days_back=7)
        
        assert "within 7 days" in str(exc_info.value).lower()
        assert mock_fetch.call_count == 8  # 0 to 7 days back = 8 attempts
    
    @patch('app.bhavcopy_fetcher.BhavcopyFetcher.fetch_bhavcopy')
    def test_fetch_latest_available_default_start_date(self, mock_fetch):
        """Test fetch_latest_available uses current date when start_date is None."""
        # Setup mock
        mock_fetch.return_value = b'bhavcopy content'
        
        # Test
        fetcher = BhavcopyFetcher()
        with patch('app.bhavcopy_fetcher.datetime') as mock_datetime:
            mock_now = datetime(2024, 1, 15, 10, 30, 0)
            mock_datetime.now.return_value = mock_now
            
            content, actual_date = fetcher.fetch_latest_available()
            
            # Verify datetime.now() was called
            mock_datetime.now.assert_called_once()
    
    def test_context_manager(self):
        """Test BhavcopyFetcher can be used as context manager."""
        with BhavcopyFetcher() as fetcher:
            assert fetcher is not None
            assert hasattr(fetcher, 'session')
        
        # Session should be closed after context exit
        # (We can't easily verify this without mocking, but the code path is tested)
