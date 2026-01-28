"""
File Handler Component for NSE F&O Bhavcopy Processor.

This module handles validation and parsing of uploaded symbol files.
Supports both .txt (one symbol per line) and .csv (first column) formats.
"""

import logging
from typing import List, Tuple
from io import StringIO
import csv

logger = logging.getLogger(__name__)


class ValidationResult:
    """Result of file validation operation."""
    
    def __init__(self, success: bool, error_message: str = ""):
        """
        Initialize validation result.
        
        Args:
            success: Whether validation succeeded
            error_message: Error message if validation failed
        """
        self.success = success
        self.error_message = error_message
    
    def __repr__(self):
        return f"ValidationResult(success={self.success}, error_message='{self.error_message}')"


class FileHandler:
    """
    Handles validation and parsing of uploaded symbol files.
    
    Supports:
    - .txt format: one symbol per line
    - .csv format: symbols in first column
    
    Features:
    - File extension validation
    - Symbol normalization (uppercase, trimmed)
    - Duplicate removal
    """
    
    ALLOWED_EXTENSIONS = {'.txt', '.csv'}
    
    def validate_file(self, filename: str, content: str) -> ValidationResult:
        """
        Validate file format and content.
        
        Args:
            filename: Name of the uploaded file
            content: Content of the file as string
        
        Returns:
            ValidationResult with success flag and error message
        
        Requirements:
            - 1.1: Accept .txt format
            - 1.2: Accept .csv format
            - 1.4: Reject invalid file formats
            - 1.5: Reject empty files
        """
        # Check file extension
        file_ext = self._get_file_extension(filename)
        if file_ext not in self.ALLOWED_EXTENSIONS:
            logger.warning(f"Invalid file extension: {file_ext}")
            return ValidationResult(
                success=False,
                error_message=f"Invalid file format. Please upload a .txt or .csv file."
            )
        
        # Check if file is empty
        if not content or content.strip() == "":
            logger.warning("Empty file uploaded")
            return ValidationResult(
                success=False,
                error_message="File is empty. Please upload a file with at least one symbol."
            )
        
        logger.info(f"File validation successful: {filename}")
        return ValidationResult(success=True)
    
    def parse_symbols(self, filename: str, content: str) -> List[str]:
        """
        Extract symbols from file, normalize to uppercase, and remove whitespace.
        
        Args:
            filename: Name of the uploaded file
            content: Content of the file as string
        
        Returns:
            List of normalized symbol strings (uppercase, trimmed, no duplicates)
        
        Raises:
            ValueError: If file format is unsupported or parsing fails
        
        Requirements:
            - 1.1: Handle .txt format (one symbol per line)
            - 1.2: Handle .csv format (first column)
            - 1.3: Validate symbols
            - 8.1: Remove whitespace from symbols
            - 8.2: Convert symbols to uppercase
        """
        try:
            file_ext = self._get_file_extension(filename)
            
            if file_ext == '.txt':
                symbols = self._parse_txt(content)
            elif file_ext == '.csv':
                symbols = self._parse_csv(content)
            else:
                logger.error(f"Unsupported file extension: {file_ext}")
                raise ValueError(f"Unsupported file format: {file_ext}")
            
            # Normalize symbols: uppercase and trim whitespace
            normalized_symbols = [symbol.strip().upper() for symbol in symbols if symbol.strip()]
            
            # Remove duplicates while preserving order
            unique_symbols = list(dict.fromkeys(normalized_symbols))
            
            logger.info(f"Parsed {len(unique_symbols)} unique symbols from {filename}")
            return unique_symbols
        except Exception as e:
            logger.error(f"Error parsing symbols from {filename}: {str(e)}")
            raise ValueError(f"Failed to parse symbols: {str(e)}")
    
    def _get_file_extension(self, filename: str) -> str:
        """
        Extract file extension from filename.
        
        Args:
            filename: Name of the file
        
        Returns:
            File extension including the dot (e.g., '.txt', '.csv')
        """
        if '.' not in filename:
            return ''
        return '.' + filename.rsplit('.', 1)[1].lower()
    
    def _parse_txt(self, content: str) -> List[str]:
        """
        Parse symbols from .txt file (one symbol per line).
        
        Args:
            content: Content of the .txt file
        
        Returns:
            List of symbols (not yet normalized)
        """
        lines = content.splitlines()
        symbols = [line.strip() for line in lines if line.strip()]
        logger.debug(f"Parsed {len(symbols)} symbols from .txt file")
        return symbols
    
    def _parse_csv(self, content: str) -> List[str]:
        """
        Parse symbols from .csv file (first column).
        
        Args:
            content: Content of the .csv file
        
        Returns:
            List of symbols from first column (not yet normalized)
        
        Raises:
            ValueError: If CSV parsing fails
        """
        try:
            symbols = []
            csv_reader = csv.reader(StringIO(content))
            
            # Skip header row if it exists (check if first row looks like a header)
            first_row = None
            try:
                first_row = next(csv_reader)
                # If first row looks like a header (e.g., "Symbol", "Symbols", etc.), skip it
                if first_row and first_row[0].lower() in ['symbol', 'symbols', 'stock', 'ticker']:
                    logger.debug("Skipping CSV header row")
                else:
                    # Not a header, include it
                    if first_row and first_row[0].strip():
                        symbols.append(first_row[0].strip())
            except StopIteration:
                logger.warning("CSV file is empty")
                return []
            
            # Parse remaining rows
            for row in csv_reader:
                if row and row[0].strip():
                    symbols.append(row[0].strip())
            
            logger.debug(f"Parsed {len(symbols)} symbols from .csv file")
            return symbols
        except Exception as e:
            logger.error(f"Error parsing CSV content: {str(e)}")
            raise ValueError(f"Failed to parse CSV file: {str(e)}")
