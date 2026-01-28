"""
Bhavcopy Fetcher Component for NSE F&O Bhavcopy Processor.

This module handles retrieval of F&O Bhavcopy files from NSE archive.
Implements retry logic, exponential backoff, and trading holiday fallback.
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Dict, Tuple
import requests

logger = logging.getLogger(__name__)


class FetchError(Exception):
    """Exception raised when Bhavcopy fetch fails."""
    pass


class BhavcopyFetcher:
    """
    Handles retrieval of F&O Bhavcopy files from NSE archive.
    
    Features:
    - URL construction with date formatting (DDMMMYYYY)
    - Browser-like request headers to avoid blocking
    - Retry logic with exponential backoff
    - Trading holiday fallback (up to 7 days)
    - Comprehensive logging of all HTTP requests
    """
    
    BASE_URL = "https://nsearchives.nseindia.com/content/fo/fo{date}bhav.csv.zip"
    
    # Month abbreviations for NSE URL format
    MONTH_ABBR = {
        1: 'JAN', 2: 'FEB', 3: 'MAR', 4: 'APR',
        5: 'MAY', 6: 'JUN', 7: 'JUL', 8: 'AUG',
        9: 'SEP', 10: 'OCT', 11: 'NOV', 12: 'DEC'
    }
    
    def __init__(self, timeout: int = 30):
        """
        Initialize BhavcopyFetcher.
        
        Args:
            timeout: HTTP request timeout in seconds (default: 30)
        """
        self.timeout = timeout
        self.session = requests.Session()
        logger.info("BhavcopyFetcher initialized")
    
    def construct_url(self, date: datetime) -> str:
        """
        Construct NSE archive URL for given date.
        
        Format: https://nsearchives.nseindia.com/content/fo/fo[DDMMMYYYY]bhav.csv.zip
        Example: https://nsearchives.nseindia.com/content/fo/fo01JAN2024bhav.csv.zip
        
        Args:
            date: Date for which to construct URL
        
        Returns:
            URL string
        
        Requirements:
            - 2.1: Construct URL using date in DDMMMYYYY format
        """
        # Format date as DDMMMYYYY
        day = f"{date.day:02d}"
        month = self.MONTH_ABBR[date.month]
        year = date.year
        date_str = f"{day}{month}{year}"
        
        url = self.BASE_URL.format(date=date_str)
        logger.debug(f"Constructed URL for {date.date()}: {url}")
        return url
    
    def get_request_headers(self) -> Dict[str, str]:
        """
        Return HTTP headers to mimic browser request.
        
        Includes User-Agent, Referer, and Accept headers to avoid being blocked
        by NSE server.
        
        Returns:
            Dictionary of HTTP headers
        
        Requirements:
            - 2.2: Include Chrome User-Agent header
            - 7.1: Include User-Agent header mimicking Chrome
            - 7.2: Include appropriate Referer and Accept headers
        """
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Referer': 'https://www.nseindia.com/',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'same-origin',
            'Cache-Control': 'max-age=0'
        }
        logger.debug("Request headers prepared")
        return headers
    
    def fetch_bhavcopy(self, date: datetime, max_retries: int = 3) -> bytes:
        """
        Download Bhavcopy zip file with retry logic.
        
        Implements exponential backoff: 1s, 2s, 4s delays between retries.
        Logs all HTTP requests and responses.
        
        Args:
            date: Date for which to fetch Bhavcopy
            max_retries: Maximum number of retry attempts (default: 3)
        
        Returns:
            Zip file content as bytes
        
        Raises:
            FetchError: If all retries fail
        
        Requirements:
            - 2.2: Include Chrome User-Agent header
            - 2.5: Retry up to 3 times with exponential backoff
            - 7.3: Implement minimum delay of 1 second between retries
            - 7.4: Log all HTTP request attempts and responses
        """
        url = self.construct_url(date)
        headers = self.get_request_headers()
        
        for attempt in range(1, max_retries + 1):
            try:
                logger.info(f"Fetching Bhavcopy for {date.date()} (attempt {attempt}/{max_retries})")
                logger.debug(f"Request URL: {url}")
                logger.debug(f"Request headers: {headers}")
                
                response = self.session.get(
                    url,
                    headers=headers,
                    timeout=self.timeout,
                    allow_redirects=True
                )
                
                logger.info(f"Response status code: {response.status_code}")
                # Safely log response headers
                try:
                    logger.debug(f"Response headers: {dict(response.headers)}")
                except (TypeError, AttributeError):
                    logger.debug("Response headers: (unable to convert)")

                
                # Check if request was successful
                if response.status_code == 200:
                    content_length = len(response.content)
                    logger.info(f"Successfully fetched Bhavcopy for {date.date()} ({content_length} bytes)")
                    return response.content
                
                # Handle specific error codes
                if response.status_code == 404:
                    logger.warning(f"Bhavcopy not found for {date.date()} (HTTP 404)")
                    raise FetchError(f"Bhavcopy not available for {date.date()}")
                
                if response.status_code == 403:
                    logger.warning(f"Access forbidden for {date.date()} (HTTP 403)")
                    # Don't retry on 403, likely blocked
                    raise FetchError(f"Access denied by NSE server (HTTP 403)")
                
                # For other error codes, log and retry
                logger.warning(f"HTTP {response.status_code} received for {date.date()}")
                
            except requests.exceptions.Timeout:
                logger.error(f"Request timeout for {date.date()} (attempt {attempt}/{max_retries})")
            except requests.exceptions.ConnectionError as e:
                logger.error(f"Connection error for {date.date()}: {str(e)} (attempt {attempt}/{max_retries})")
            except FetchError:
                # Re-raise FetchError without retry
                raise
            except Exception as e:
                logger.error(f"Unexpected error fetching Bhavcopy: {str(e)} (attempt {attempt}/{max_retries})")
            
            # Exponential backoff: 1s, 2s, 4s
            if attempt < max_retries:
                delay = 2 ** (attempt - 1)  # 1, 2, 4 seconds
                logger.info(f"Retrying in {delay} seconds...")
                time.sleep(delay)
        
        # All retries exhausted
        error_msg = f"Failed to fetch Bhavcopy for {date.date()} after {max_retries} attempts"
        logger.error(error_msg)
        raise FetchError(error_msg)
    
    def fetch_latest_available(
        self,
        start_date: datetime = None,
        max_days_back: int = 7
    ) -> Tuple[bytes, datetime]:
        """
        Attempt to fetch Bhavcopy, falling back to previous days.
        
        Handles trading holidays by trying previous calendar days up to
        max_days_back. Returns the actual date of the retrieved file.
        
        Args:
            start_date: Starting date (default: today)
            max_days_back: Maximum number of days to look back (default: 7)
        
        Returns:
            Tuple of (zip content as bytes, actual date retrieved)
        
        Raises:
            FetchError: If no file found within max_days_back
        
        Requirements:
            - 2.3: Attempt to fetch previous trading day's file when unavailable
            - 6.1: Attempt to fetch from previous calendar day
            - 6.2: Continue attempting up to 7 days back
        """
        if start_date is None:
            start_date = datetime.now()
        
        logger.info(f"Attempting to fetch latest available Bhavcopy starting from {start_date.date()}")
        
        for days_back in range(max_days_back + 1):
            current_date = start_date - timedelta(days=days_back)
            
            try:
                logger.info(f"Trying date: {current_date.date()} ({days_back} days back)")
                content = self.fetch_bhavcopy(current_date, max_retries=3)
                logger.info(f"Successfully fetched Bhavcopy for {current_date.date()}")
                return content, current_date
            
            except FetchError as e:
                logger.warning(f"Failed to fetch for {current_date.date()}: {str(e)}")
                # Continue to next date
                continue
        
        # No file found within the lookback period
        error_msg = f"No Bhavcopy file found within {max_days_back} days from {start_date.date()}"
        logger.error(error_msg)
        raise FetchError(error_msg)
    
    def close(self):
        """Close the HTTP session."""
        self.session.close()
        logger.debug("HTTP session closed")
    
    def __enter__(self):
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
