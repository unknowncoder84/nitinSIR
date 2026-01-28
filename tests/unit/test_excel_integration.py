"""
Integration test for DataProcessor and ExcelGenerator.

Verifies that the output from DataProcessor can be successfully
consumed by ExcelGenerator to create a valid Excel file.
"""

import pytest
import pandas as pd
from io import BytesIO
from openpyxl import load_workbook
from app.data_processor import DataProcessor
from app.excel_generator import ExcelGenerator


class TestDataProcessorExcelGeneratorIntegration:
    """Test integration between DataProcessor and ExcelGenerator."""
    
    @pytest.fixture
    def processor(self):
        """Create DataProcessor instance."""
        return DataProcessor()
    
    @pytest.fixture
    def generator(self):
        """Create ExcelGenerator instance."""
        return ExcelGenerator()
    
    @pytest.fixture
    def sample_bhavcopy_data(self):
        """Sample Bhavcopy data with mixed option types."""
        return pd.DataFrame({
            'INSTRUMENT': ['OPTSTK', 'OPTSTK', 'OPTSTK', 'OPTSTK', 'OPTSTK'],
            'SYMBOL': ['RELIANCE', 'RELIANCE', 'TCS', 'TCS', 'INFY'],
            'EXPIRY_DT': ['30-JAN-2025'] * 5,
            'STRIKE_PR': [2500.0, 2400.0, 3500.0, 3400.0, 1500.0],
            'OPTION_TYP': ['CE', 'PE', 'CE', 'PE', 'CE'],
            'OPEN': [120.0, 95.0, 85.0, 65.0, 42.0],
            'HIGH': [130.0, 100.0, 92.0, 70.0, 48.0],
            'LOW': [118.0, 93.0, 83.0, 63.0, 40.0],
            'CLOSE': [125.5, 98.5, 89.75, 67.25, 45.25],
            'SETTLE_PR': [125.0, 98.0, 90.0, 67.0, 45.0],
            'CONTRACTS': [500, 400, 600, 300, 450],
            'VAL_INLAKH': [6250.0, 3920.0, 5385.0, 2017.5, 2025.0],
            'OPEN_INT': [1000, 800, 2000, 1200, 1500],
            'CHG_IN_OI': [50, -20, 100, 30, 75]
        })
    
    def test_end_to_end_processing(self, processor, generator, sample_bhavcopy_data):
        """Test complete flow from filtering to Excel generation."""
        # Filter data by symbols
        symbols = ['RELIANCE', 'TCS']
        filtered_df = processor.filter_by_symbols(sample_bhavcopy_data, symbols)
        
        # Separate by option type
        calls_df, puts_df = processor.separate_by_option_type(filtered_df)
        
        # Generate Excel
        excel_buffer = generator.create_workbook(calls_df, puts_df)
        
        # Verify Excel structure
        wb = load_workbook(excel_buffer)
        assert 'Calls' in wb.sheetnames
        assert 'Puts' in wb.sheetnames
        
        # Verify Calls sheet
        calls_sheet = wb['Calls']
        assert calls_sheet.max_row == 3  # 2 calls + 1 header
        
        # Verify Puts sheet
        puts_sheet = wb['Puts']
        assert puts_sheet.max_row == 3  # 2 puts + 1 header
    
    def test_column_preservation_through_pipeline(self, processor, generator, sample_bhavcopy_data):
        """Test that all columns are preserved through the entire pipeline."""
        symbols = ['RELIANCE', 'TCS', 'INFY']
        filtered_df = processor.filter_by_symbols(sample_bhavcopy_data, symbols)
        calls_df, puts_df = processor.separate_by_option_type(filtered_df)
        
        excel_buffer = generator.create_workbook(calls_df, puts_df)
        wb = load_workbook(excel_buffer)
        calls_sheet = wb['Calls']
        
        # Get headers from Excel
        excel_headers = [cell.value for cell in calls_sheet[1]]
        
        # Verify all original columns are present
        original_columns = list(sample_bhavcopy_data.columns)
        assert excel_headers == original_columns
    
    def test_no_matching_symbols(self, processor, generator, sample_bhavcopy_data):
        """Test handling when no symbols match."""
        symbols = ['NONEXISTENT']
        filtered_df = processor.filter_by_symbols(sample_bhavcopy_data, symbols)
        calls_df, puts_df = processor.separate_by_option_type(filtered_df)
        
        # Both should be empty
        assert len(calls_df) == 0
        assert len(puts_df) == 0
        
        # Excel should still be created with headers
        excel_buffer = generator.create_workbook(calls_df, puts_df)
        wb = load_workbook(excel_buffer)
        
        assert 'Calls' in wb.sheetnames
        assert 'Puts' in wb.sheetnames
        assert wb['Calls'].max_row == 1  # Headers only
        assert wb['Puts'].max_row == 1   # Headers only
    
    def test_only_calls_no_puts(self, processor, generator):
        """Test when filtered data contains only Call options."""
        data = pd.DataFrame({
            'SYMBOL': ['TEST1', 'TEST2'],
            'OPTION_TYP': ['CE', 'CE'],
            'STRIKE_PR': [1000.0, 1100.0],
            'CLOSE': [50.0, 55.0]
        })
        
        symbols = ['TEST1', 'TEST2']
        filtered_df = processor.filter_by_symbols(data, symbols)
        calls_df, puts_df = processor.separate_by_option_type(filtered_df)
        
        assert len(calls_df) == 2
        assert len(puts_df) == 0
        
        excel_buffer = generator.create_workbook(calls_df, puts_df)
        wb = load_workbook(excel_buffer)
        
        assert wb['Calls'].max_row == 3  # 2 data + 1 header
        assert wb['Puts'].max_row == 1   # Headers only
    
    def test_only_puts_no_calls(self, processor, generator):
        """Test when filtered data contains only Put options."""
        data = pd.DataFrame({
            'SYMBOL': ['TEST1', 'TEST2'],
            'OPTION_TYP': ['PE', 'PE'],
            'STRIKE_PR': [900.0, 950.0],
            'CLOSE': [45.0, 48.0]
        })
        
        symbols = ['TEST1', 'TEST2']
        filtered_df = processor.filter_by_symbols(data, symbols)
        calls_df, puts_df = processor.separate_by_option_type(filtered_df)
        
        assert len(calls_df) == 0
        assert len(puts_df) == 2
        
        excel_buffer = generator.create_workbook(calls_df, puts_df)
        wb = load_workbook(excel_buffer)
        
        assert wb['Calls'].max_row == 1  # Headers only
        assert wb['Puts'].max_row == 3   # 2 data + 1 header
    
    def test_summary_reflects_filtered_counts(self, processor, generator, sample_bhavcopy_data):
        """Test that summary information reflects actual filtered counts."""
        symbols = ['RELIANCE']
        filtered_df = processor.filter_by_symbols(sample_bhavcopy_data, symbols)
        calls_df, puts_df = processor.separate_by_option_type(filtered_df)
        
        excel_buffer = generator.create_workbook(calls_df, puts_df)
        wb = load_workbook(excel_buffer)
        
        # Verify summary contains correct counts
        assert "Calls: 1" in wb.properties.subject
        assert "Puts: 1" in wb.properties.subject
