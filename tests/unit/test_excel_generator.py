"""
Unit tests for ExcelGenerator component.

Tests cover:
- Workbook creation with Calls and Puts sheets
- Empty data handling
- Large dataset handling
- Special characters in data
- Summary information
- Column preservation
"""

import pytest
import pandas as pd
from io import BytesIO
from openpyxl import load_workbook
from app.excel_generator import ExcelGenerator


class TestExcelGenerator:
    """Test suite for ExcelGenerator class."""
    
    @pytest.fixture
    def generator(self):
        """Create ExcelGenerator instance."""
        return ExcelGenerator()
    
    @pytest.fixture
    def sample_calls_data(self):
        """Sample Call options data."""
        return pd.DataFrame({
            'SYMBOL': ['RELIANCE', 'TCS', 'INFY'],
            'OPTION_TYP': ['CE', 'CE', 'CE'],
            'STRIKE_PR': [2500.0, 3500.0, 1500.0],
            'CLOSE': [125.5, 89.75, 45.25],
            'OPEN_INT': [1000, 2000, 1500]
        })
    
    @pytest.fixture
    def sample_puts_data(self):
        """Sample Put options data."""
        return pd.DataFrame({
            'SYMBOL': ['RELIANCE', 'TCS'],
            'OPTION_TYP': ['PE', 'PE'],
            'STRIKE_PR': [2400.0, 3400.0],
            'CLOSE': [98.5, 67.25],
            'OPEN_INT': [800, 1200]
        })
    
    def test_create_workbook_basic(self, generator, sample_calls_data, sample_puts_data):
        """Test basic workbook creation with sample data."""
        # Create workbook
        excel_buffer = generator.create_workbook(sample_calls_data, sample_puts_data)
        
        # Verify it's a BytesIO object
        assert isinstance(excel_buffer, BytesIO)
        
        # Load workbook to verify structure
        wb = load_workbook(excel_buffer)
        
        # Verify sheet names
        assert 'Calls' in wb.sheetnames
        assert 'Puts' in wb.sheetnames
        assert len(wb.sheetnames) == 2
        
        # Verify sheet order
        assert wb.sheetnames[0] == 'Calls'
        assert wb.sheetnames[1] == 'Puts'
    
    def test_calls_sheet_content(self, generator, sample_calls_data, sample_puts_data):
        """Test that Calls sheet contains correct data."""
        excel_buffer = generator.create_workbook(sample_calls_data, sample_puts_data)
        wb = load_workbook(excel_buffer)
        calls_sheet = wb['Calls']
        
        # Verify headers (first row)
        headers = [cell.value for cell in calls_sheet[1]]
        expected_headers = list(sample_calls_data.columns)
        assert headers == expected_headers
        
        # Verify data rows
        # Row 1 is headers, data starts at row 2
        assert calls_sheet.cell(row=2, column=1).value == 'RELIANCE'
        assert calls_sheet.cell(row=3, column=1).value == 'TCS'
        assert calls_sheet.cell(row=4, column=1).value == 'INFY'
        
        # Verify number of rows (header + data)
        assert calls_sheet.max_row == len(sample_calls_data) + 1
    
    def test_puts_sheet_content(self, generator, sample_calls_data, sample_puts_data):
        """Test that Puts sheet contains correct data."""
        excel_buffer = generator.create_workbook(sample_calls_data, sample_puts_data)
        wb = load_workbook(excel_buffer)
        puts_sheet = wb['Puts']
        
        # Verify headers
        headers = [cell.value for cell in puts_sheet[1]]
        expected_headers = list(sample_puts_data.columns)
        assert headers == expected_headers
        
        # Verify data rows
        assert puts_sheet.cell(row=2, column=1).value == 'RELIANCE'
        assert puts_sheet.cell(row=3, column=1).value == 'TCS'
        
        # Verify number of rows
        assert puts_sheet.max_row == len(sample_puts_data) + 1
    
    def test_empty_calls_data(self, generator, sample_puts_data):
        """Test handling of empty Calls DataFrame."""
        empty_calls = pd.DataFrame(columns=['SYMBOL', 'OPTION_TYP', 'STRIKE_PR', 'CLOSE', 'OPEN_INT'])
        
        excel_buffer = generator.create_workbook(empty_calls, sample_puts_data)
        wb = load_workbook(excel_buffer)
        calls_sheet = wb['Calls']
        
        # Should have headers but no data rows
        headers = [cell.value for cell in calls_sheet[1]]
        assert headers == list(empty_calls.columns)
        assert calls_sheet.max_row == 1  # Only header row
    
    def test_empty_puts_data(self, generator, sample_calls_data):
        """Test handling of empty Puts DataFrame."""
        empty_puts = pd.DataFrame(columns=['SYMBOL', 'OPTION_TYP', 'STRIKE_PR', 'CLOSE', 'OPEN_INT'])
        
        excel_buffer = generator.create_workbook(sample_calls_data, empty_puts)
        wb = load_workbook(excel_buffer)
        puts_sheet = wb['Puts']
        
        # Should have headers but no data rows
        headers = [cell.value for cell in puts_sheet[1]]
        assert headers == list(empty_puts.columns)
        assert puts_sheet.max_row == 1  # Only header row
    
    def test_both_empty_data(self, generator):
        """Test handling when both DataFrames are empty."""
        empty_calls = pd.DataFrame(columns=['SYMBOL', 'OPTION_TYP'])
        empty_puts = pd.DataFrame(columns=['SYMBOL', 'OPTION_TYP'])
        
        excel_buffer = generator.create_workbook(empty_calls, empty_puts)
        wb = load_workbook(excel_buffer)
        
        # Both sheets should exist with headers only
        assert 'Calls' in wb.sheetnames
        assert 'Puts' in wb.sheetnames
        assert wb['Calls'].max_row == 1
        assert wb['Puts'].max_row == 1
    
    def test_special_characters_in_data(self, generator):
        """Test handling of special characters in data."""
        calls_with_special = pd.DataFrame({
            'SYMBOL': ['M&M', 'L&T', 'A-B'],
            'OPTION_TYP': ['CE', 'CE', 'CE'],
            'DESCRIPTION': ['Mahindra & Mahindra', 'L&T Ltd.', 'A-B Corp'],
            'STRIKE_PR': [1500.0, 2000.0, 500.0]
        })
        
        puts_with_special = pd.DataFrame({
            'SYMBOL': ['M&M'],
            'OPTION_TYP': ['PE'],
            'DESCRIPTION': ['Mahindra & Mahindra'],
            'STRIKE_PR': [1400.0]
        })
        
        excel_buffer = generator.create_workbook(calls_with_special, puts_with_special)
        wb = load_workbook(excel_buffer)
        calls_sheet = wb['Calls']
        
        # Verify special characters are preserved
        assert calls_sheet.cell(row=2, column=1).value == 'M&M'
        assert calls_sheet.cell(row=3, column=1).value == 'L&T'
        assert calls_sheet.cell(row=4, column=1).value == 'A-B'
    
    def test_large_dataset(self, generator):
        """Test handling of large datasets (1000+ rows)."""
        # Create large dataset
        large_calls = pd.DataFrame({
            'SYMBOL': [f'STOCK{i}' for i in range(1000)],
            'OPTION_TYP': ['CE'] * 1000,
            'STRIKE_PR': [float(i * 10) for i in range(1000)],
            'CLOSE': [float(i * 0.5) for i in range(1000)]
        })
        
        large_puts = pd.DataFrame({
            'SYMBOL': [f'STOCK{i}' for i in range(500)],
            'OPTION_TYP': ['PE'] * 500,
            'STRIKE_PR': [float(i * 10) for i in range(500)],
            'CLOSE': [float(i * 0.5) for i in range(500)]
        })
        
        excel_buffer = generator.create_workbook(large_calls, large_puts)
        wb = load_workbook(excel_buffer)
        
        # Verify row counts
        assert wb['Calls'].max_row == 1001  # 1000 data + 1 header
        assert wb['Puts'].max_row == 501    # 500 data + 1 header
    
    def test_column_preservation(self, generator):
        """Test that all columns from DataFrame are preserved in Excel."""
        calls_many_cols = pd.DataFrame({
            'COL1': ['A', 'B'],
            'COL2': ['C', 'D'],
            'COL3': ['E', 'F'],
            'COL4': ['G', 'H'],
            'COL5': ['I', 'J'],
            'COL6': ['K', 'L'],
            'COL7': ['M', 'N'],
            'COL8': ['O', 'P']
        })
        
        puts_many_cols = pd.DataFrame({
            'COL1': ['X'],
            'COL2': ['Y'],
            'COL3': ['Z'],
            'COL4': ['W'],
            'COL5': ['V'],
            'COL6': ['U'],
            'COL7': ['T'],
            'COL8': ['S']
        })
        
        excel_buffer = generator.create_workbook(calls_many_cols, puts_many_cols)
        wb = load_workbook(excel_buffer)
        calls_sheet = wb['Calls']
        
        # Verify all columns are present
        headers = [cell.value for cell in calls_sheet[1]]
        assert len(headers) == 8
        assert headers == ['COL1', 'COL2', 'COL3', 'COL4', 'COL5', 'COL6', 'COL7', 'COL8']
    
    def test_add_summary_info(self, generator):
        """Test that summary information is added to workbook metadata."""
        calls_data = pd.DataFrame({'SYMBOL': ['A', 'B', 'C']})
        puts_data = pd.DataFrame({'SYMBOL': ['X', 'Y']})
        
        excel_buffer = generator.create_workbook(calls_data, puts_data)
        wb = load_workbook(excel_buffer)
        
        # Verify workbook properties
        assert wb.properties.title == "NSE F&O Bhavcopy - Filtered Data"
        assert "Calls: 3" in wb.properties.subject
        assert "Puts: 2" in wb.properties.subject
        assert "Total Call options: 3" in wb.properties.description
        assert "Total Put options: 2" in wb.properties.description
    
    def test_numeric_data_types(self, generator):
        """Test that numeric data types are preserved."""
        calls_numeric = pd.DataFrame({
            'SYMBOL': ['TEST'],
            'STRIKE_PR': [2500.50],
            'CLOSE': [125.75],
            'OPEN_INT': [1000],
            'CONTRACTS': [500]
        })
        
        puts_numeric = pd.DataFrame({
            'SYMBOL': ['TEST'],
            'STRIKE_PR': [2400.25],
            'CLOSE': [98.50],
            'OPEN_INT': [800],
            'CONTRACTS': [400]
        })
        
        excel_buffer = generator.create_workbook(calls_numeric, puts_numeric)
        wb = load_workbook(excel_buffer)
        calls_sheet = wb['Calls']
        
        # Verify numeric values are preserved
        assert calls_sheet.cell(row=2, column=2).value == 2500.50
        assert calls_sheet.cell(row=2, column=3).value == 125.75
        assert calls_sheet.cell(row=2, column=4).value == 1000
    
    def test_header_styling(self, generator, sample_calls_data, sample_puts_data):
        """Test that headers are styled (bold, background color)."""
        excel_buffer = generator.create_workbook(sample_calls_data, sample_puts_data)
        wb = load_workbook(excel_buffer)
        calls_sheet = wb['Calls']
        
        # Check first header cell styling
        header_cell = calls_sheet.cell(row=1, column=1)
        assert header_cell.font.bold is True
        # Check that background color is set (RGB value may vary slightly by openpyxl version)
        assert header_cell.fill.start_color.rgb in ['FFCCCCCC', '00CCCCCC']  # Gray background
    
    def test_bytesio_seeked_to_start(self, generator, sample_calls_data, sample_puts_data):
        """Test that BytesIO pointer is at the beginning."""
        excel_buffer = generator.create_workbook(sample_calls_data, sample_puts_data)
        
        # Verify pointer is at start
        assert excel_buffer.tell() == 0
        
        # Verify we can read the content
        content = excel_buffer.read()
        assert len(content) > 0
        
        # Verify it's a valid Excel file (starts with PK for zip format)
        excel_buffer.seek(0)
        assert excel_buffer.read(2) == b'PK'
