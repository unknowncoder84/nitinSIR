"""
Unit tests for FileHandler component.

Tests file validation and symbol parsing for both .txt and .csv formats.
"""

import pytest
from app.file_handler import FileHandler, ValidationResult


class TestFileHandlerValidation:
    """Test file validation functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.handler = FileHandler()
    
    def test_validate_txt_file_success(self):
        """Test validation of valid .txt file."""
        content = "RELIANCE\nTCS\nINFY"
        result = self.handler.validate_file("symbols.txt", content)
        
        assert result.success is True
        assert result.error_message == ""
    
    def test_validate_csv_file_success(self):
        """Test validation of valid .csv file."""
        content = "Symbol\nRELIANCE\nTCS\nINFY"
        result = self.handler.validate_file("symbols.csv", content)
        
        assert result.success is True
        assert result.error_message == ""
    
    def test_validate_invalid_extension(self):
        """Test rejection of invalid file format (Requirement 1.4)."""
        content = "RELIANCE\nTCS"
        result = self.handler.validate_file("symbols.xlsx", content)
        
        assert result.success is False
        assert "Invalid file format" in result.error_message
        assert ".txt or .csv" in result.error_message
    
    def test_validate_empty_file(self):
        """Test rejection of empty file (Requirement 1.5)."""
        result = self.handler.validate_file("symbols.txt", "")
        
        assert result.success is False
        assert "empty" in result.error_message.lower()
    
    def test_validate_whitespace_only_file(self):
        """Test rejection of file with only whitespace (Requirement 1.5)."""
        result = self.handler.validate_file("symbols.txt", "   \n\n  \t  ")
        
        assert result.success is False
        assert "empty" in result.error_message.lower()
    
    def test_validate_no_extension(self):
        """Test rejection of file without extension."""
        content = "RELIANCE\nTCS"
        result = self.handler.validate_file("symbols", content)
        
        assert result.success is False
        assert "Invalid file format" in result.error_message
    
    def test_validate_case_insensitive_extension(self):
        """Test that file extensions are case-insensitive."""
        content = "RELIANCE\nTCS"
        
        result_upper = self.handler.validate_file("symbols.TXT", content)
        assert result_upper.success is True
        
        result_mixed = self.handler.validate_file("symbols.CsV", content)
        assert result_mixed.success is True


class TestFileHandlerParsingTxt:
    """Test symbol parsing from .txt files."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.handler = FileHandler()
    
    def test_parse_txt_basic(self):
        """Test basic .txt file parsing (Requirement 1.1)."""
        content = "RELIANCE\nTCS\nINFY"
        symbols = self.handler.parse_symbols("symbols.txt", content)
        
        assert symbols == ["RELIANCE", "TCS", "INFY"]
    
    def test_parse_txt_with_whitespace(self):
        """Test .txt parsing with whitespace removal (Requirement 8.1)."""
        content = "  RELIANCE  \n\tTCS\t\n INFY "
        symbols = self.handler.parse_symbols("symbols.txt", content)
        
        assert symbols == ["RELIANCE", "TCS", "INFY"]
    
    def test_parse_txt_lowercase_to_uppercase(self):
        """Test .txt parsing with uppercase conversion (Requirement 8.2)."""
        content = "reliance\ntcs\ninfy"
        symbols = self.handler.parse_symbols("symbols.txt", content)
        
        assert symbols == ["RELIANCE", "TCS", "INFY"]
    
    def test_parse_txt_mixed_case(self):
        """Test .txt parsing with mixed case conversion (Requirement 8.2)."""
        content = "Reliance\nTcS\nInFy"
        symbols = self.handler.parse_symbols("symbols.txt", content)
        
        assert symbols == ["RELIANCE", "TCS", "INFY"]
    
    def test_parse_txt_remove_duplicates(self):
        """Test duplicate removal from .txt file."""
        content = "RELIANCE\nTCS\nRELIANCE\nINFY\nTCS"
        symbols = self.handler.parse_symbols("symbols.txt", content)
        
        # Should preserve order of first occurrence
        assert symbols == ["RELIANCE", "TCS", "INFY"]
    
    def test_parse_txt_empty_lines(self):
        """Test .txt parsing with empty lines."""
        content = "RELIANCE\n\nTCS\n\n\nINFY\n"
        symbols = self.handler.parse_symbols("symbols.txt", content)
        
        assert symbols == ["RELIANCE", "TCS", "INFY"]
    
    def test_parse_txt_single_symbol(self):
        """Test .txt parsing with single symbol."""
        content = "RELIANCE"
        symbols = self.handler.parse_symbols("symbols.txt", content)
        
        assert symbols == ["RELIANCE"]
    
    def test_parse_txt_windows_line_endings(self):
        """Test .txt parsing with Windows line endings (CRLF)."""
        content = "RELIANCE\r\nTCS\r\nINFY"
        symbols = self.handler.parse_symbols("symbols.txt", content)
        
        assert symbols == ["RELIANCE", "TCS", "INFY"]


class TestFileHandlerParsingCsv:
    """Test symbol parsing from .csv files."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.handler = FileHandler()
    
    def test_parse_csv_basic(self):
        """Test basic .csv file parsing (Requirement 1.2)."""
        content = "RELIANCE\nTCS\nINFY"
        symbols = self.handler.parse_symbols("symbols.csv", content)
        
        assert symbols == ["RELIANCE", "TCS", "INFY"]
    
    def test_parse_csv_with_header(self):
        """Test .csv parsing with header row (Requirement 1.2)."""
        content = "Symbol\nRELIANCE\nTCS\nINFY"
        symbols = self.handler.parse_symbols("symbols.csv", content)
        
        # Header should be skipped
        assert symbols == ["RELIANCE", "TCS", "INFY"]
    
    def test_parse_csv_with_multiple_columns(self):
        """Test .csv parsing with multiple columns (only first column used)."""
        content = "Symbol,Name,Sector\nRELIANCE,Reliance Industries,Energy\nTCS,Tata Consultancy,IT\nINFY,Infosys,IT"
        symbols = self.handler.parse_symbols("symbols.csv", content)
        
        # Should only extract first column, skip header
        assert symbols == ["RELIANCE", "TCS", "INFY"]
    
    def test_parse_csv_with_whitespace(self):
        """Test .csv parsing with whitespace removal (Requirement 8.1)."""
        content = "  RELIANCE  \n\tTCS\t\n INFY "
        symbols = self.handler.parse_symbols("symbols.csv", content)
        
        assert symbols == ["RELIANCE", "TCS", "INFY"]
    
    def test_parse_csv_lowercase_to_uppercase(self):
        """Test .csv parsing with uppercase conversion (Requirement 8.2)."""
        content = "reliance\ntcs\ninfy"
        symbols = self.handler.parse_symbols("symbols.csv", content)
        
        assert symbols == ["RELIANCE", "TCS", "INFY"]
    
    def test_parse_csv_remove_duplicates(self):
        """Test duplicate removal from .csv file."""
        content = "RELIANCE\nTCS\nRELIANCE\nINFY\nTCS"
        symbols = self.handler.parse_symbols("symbols.csv", content)
        
        # Should preserve order of first occurrence
        assert symbols == ["RELIANCE", "TCS", "INFY"]
    
    def test_parse_csv_empty_rows(self):
        """Test .csv parsing with empty rows."""
        content = "RELIANCE\n\nTCS\n\n\nINFY\n"
        symbols = self.handler.parse_symbols("symbols.csv", content)
        
        assert symbols == ["RELIANCE", "TCS", "INFY"]
    
    def test_parse_csv_quoted_values(self):
        """Test .csv parsing with quoted values."""
        content = '"RELIANCE"\n"TCS"\n"INFY"'
        symbols = self.handler.parse_symbols("symbols.csv", content)
        
        assert symbols == ["RELIANCE", "TCS", "INFY"]
    
    def test_parse_csv_with_commas_in_quotes(self):
        """Test .csv parsing with commas inside quoted values."""
        content = '"RELIANCE","Reliance Industries, Ltd"\n"TCS","Tata Consultancy Services"\n"INFY","Infosys Limited"'
        symbols = self.handler.parse_symbols("symbols.csv", content)
        
        assert symbols == ["RELIANCE", "TCS", "INFY"]


class TestFileHandlerEdgeCases:
    """Test edge cases and special scenarios."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.handler = FileHandler()
    
    def test_parse_large_symbol_list(self):
        """Test parsing a large number of symbols."""
        # Generate 1000 unique symbols
        symbols_content = "\n".join([f"SYMBOL{i}" for i in range(1000)])
        symbols = self.handler.parse_symbols("symbols.txt", symbols_content)
        
        assert len(symbols) == 1000
        assert symbols[0] == "SYMBOL0"
        assert symbols[999] == "SYMBOL999"
    
    def test_parse_symbols_with_numbers(self):
        """Test parsing symbols containing numbers."""
        content = "SYMBOL1\nSYMBOL2\nSYMBOL123"
        symbols = self.handler.parse_symbols("symbols.txt", content)
        
        assert symbols == ["SYMBOL1", "SYMBOL2", "SYMBOL123"]
    
    def test_parse_symbols_with_special_chars(self):
        """Test parsing symbols with special characters (hyphens, ampersands)."""
        content = "M&M\nL&T\nSBI-LIFE"
        symbols = self.handler.parse_symbols("symbols.txt", content)
        
        assert symbols == ["M&M", "L&T", "SBI-LIFE"]
    
    def test_validation_result_repr(self):
        """Test ValidationResult string representation."""
        result = ValidationResult(success=True)
        assert "success=True" in repr(result)
        
        result_error = ValidationResult(success=False, error_message="Test error")
        assert "success=False" in repr(result_error)
        assert "Test error" in repr(result_error)
    
    def test_get_file_extension_helper(self):
        """Test the _get_file_extension helper method."""
        handler = FileHandler()
        
        assert handler._get_file_extension("file.txt") == ".txt"
        assert handler._get_file_extension("file.csv") == ".csv"
        assert handler._get_file_extension("file.TXT") == ".txt"
        assert handler._get_file_extension("file.CSV") == ".csv"
        assert handler._get_file_extension("file") == ""
        assert handler._get_file_extension("file.tar.gz") == ".gz"
