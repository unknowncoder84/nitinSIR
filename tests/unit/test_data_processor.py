"""
Unit tests for DataProcessor component.

Tests in-memory zip extraction, CSV parsing, symbol filtering, and option type separation.
"""

import pytest
import zipfile
from io import BytesIO
import pandas as pd
from app.data_processor import DataProcessor


class TestDataProcessorUnzip:
    """Test in-memory zip extraction functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.processor = DataProcessor()
    
    def create_test_zip(self, csv_content: str, filename: str = "test.csv") -> bytes:
        """Helper to create a test zip file in memory."""
        zip_buffer = BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            zip_file.writestr(filename, csv_content)
        return zip_buffer.getvalue()
    
    def test_unzip_basic(self):
        """Test basic in-memory unzip operation (Requirement 3.1)."""
        csv_content = "SYMBOL,PRICE\nRELIANCE,2500\nTCS,3500"
        zip_content = self.create_test_zip(csv_content)
        
        result = self.processor.unzip_in_memory(zip_content)
        
        assert result == csv_content
    
    def test_unzip_with_csv_extension(self):
        """Test unzip with .csv file extension."""
        csv_content = "SYMBOL,PRICE\nRELIANCE,2500"
        zip_content = self.create_test_zip(csv_content, "bhavcopy.csv")
        
        result = self.processor.unzip_in_memory(zip_content)
        
        assert result == csv_content
    
    def test_unzip_without_csv_extension(self):
        """Test unzip with file without .csv extension (should still work)."""
        csv_content = "SYMBOL,PRICE\nRELIANCE,2500"
        zip_content = self.create_test_zip(csv_content, "bhavcopy.txt")
        
        result = self.processor.unzip_in_memory(zip_content)
        
        assert result == csv_content
    
    def test_unzip_multiple_files_picks_csv(self):
        """Test unzip with multiple files picks the .csv file."""
        csv_content = "SYMBOL,PRICE\nRELIANCE,2500"
        
        zip_buffer = BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            zip_file.writestr("readme.txt", "This is a readme")
            zip_file.writestr("bhavcopy.csv", csv_content)
            zip_file.writestr("other.dat", "Other data")
        zip_content = zip_buffer.getvalue()
        
        result = self.processor.unzip_in_memory(zip_content)
        
        assert result == csv_content
    
    def test_unzip_corrupted_zip(self):
        """Test that corrupted zip raises ValueError."""
        corrupted_content = b"This is not a zip file"
        
        with pytest.raises(ValueError) as exc_info:
            self.processor.unzip_in_memory(corrupted_content)
        
        assert "corrupted" in str(exc_info.value).lower() or "zip" in str(exc_info.value).lower()
    
    def test_unzip_empty_zip(self):
        """Test that empty zip raises ValueError."""
        zip_buffer = BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            pass  # Create empty zip
        zip_content = zip_buffer.getvalue()
        
        with pytest.raises(ValueError) as exc_info:
            self.processor.unzip_in_memory(zip_content)
        
        assert "empty" in str(exc_info.value).lower()
    
    def test_unzip_utf8_encoding(self):
        """Test unzip with UTF-8 encoded content."""
        csv_content = "SYMBOL,NAME\nRELIANCE,Reliance Industries"
        zip_content = self.create_test_zip(csv_content)
        
        result = self.processor.unzip_in_memory(zip_content)
        
        assert result == csv_content
    
    def test_unzip_latin1_encoding(self):
        """Test unzip with Latin-1 encoded content."""
        csv_content = "SYMBOL,NAME\nRELIANCE,Reliance"
        
        # Create zip with Latin-1 encoding
        zip_buffer = BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            zip_file.writestr("test.csv", csv_content.encode('latin-1'))
        zip_content = zip_buffer.getvalue()
        
        result = self.processor.unzip_in_memory(zip_content)
        
        assert result == csv_content


class TestDataProcessorParseCSV:
    """Test CSV parsing functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.processor = DataProcessor()
    
    def test_parse_csv_basic(self):
        """Test basic CSV parsing (Requirement 3.2)."""
        csv_content = "SYMBOL,PRICE\nRELIANCE,2500\nTCS,3500"
        
        df = self.processor.parse_csv(csv_content)
        
        assert len(df) == 2
        assert list(df.columns) == ['SYMBOL', 'PRICE']
        assert df['SYMBOL'].tolist() == ['RELIANCE', 'TCS']
    
    def test_parse_csv_with_multiple_columns(self):
        """Test CSV parsing with multiple columns."""
        csv_content = "SYMBOL,OPEN,HIGH,LOW,CLOSE\nRELIANCE,2500,2550,2480,2530\nTCS,3500,3550,3480,3520"
        
        df = self.processor.parse_csv(csv_content)
        
        assert len(df) == 2
        assert len(df.columns) == 5
        assert 'SYMBOL' in df.columns
        assert 'OPEN' in df.columns
        assert 'CLOSE' in df.columns
    
    def test_parse_csv_with_quotes(self):
        """Test CSV parsing with quoted values."""
        csv_content = '"SYMBOL","NAME"\n"RELIANCE","Reliance Industries"\n"TCS","Tata Consultancy"'
        
        df = self.processor.parse_csv(csv_content)
        
        assert len(df) == 2
        assert df['SYMBOL'].tolist() == ['RELIANCE', 'TCS']
    
    def test_parse_csv_with_commas_in_values(self):
        """Test CSV parsing with commas inside quoted values."""
        csv_content = 'SYMBOL,NAME\nRELIANCE,"Reliance Industries, Ltd"\nTCS,"Tata Consultancy Services"'
        
        df = self.processor.parse_csv(csv_content)
        
        assert len(df) == 2
        assert 'Reliance Industries, Ltd' in df['NAME'].tolist()
    
    def test_parse_csv_empty_content(self):
        """Test that empty CSV raises ValueError."""
        csv_content = ""
        
        with pytest.raises(ValueError) as exc_info:
            self.processor.parse_csv(csv_content)
        
        assert "parsing" in str(exc_info.value).lower() or "csv" in str(exc_info.value).lower()
    
    def test_parse_csv_only_headers(self):
        """Test CSV with only headers (no data rows)."""
        csv_content = "SYMBOL,PRICE"
        
        df = self.processor.parse_csv(csv_content)
        
        assert len(df) == 0
        assert list(df.columns) == ['SYMBOL', 'PRICE']
    
    def test_parse_csv_with_numeric_values(self):
        """Test CSV parsing preserves numeric types."""
        csv_content = "SYMBOL,PRICE,VOLUME\nRELIANCE,2500.50,1000000\nTCS,3500.75,2000000"
        
        df = self.processor.parse_csv(csv_content)
        
        assert df['PRICE'].dtype in ['float64', 'float32']
        assert df['VOLUME'].dtype in ['int64', 'int32']


class TestDataProcessorFilterBySymbols:
    """Test symbol filtering functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.processor = DataProcessor()
    
    def create_test_dataframe(self) -> pd.DataFrame:
        """Helper to create a test DataFrame."""
        data = {
            'SYMBOL': ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'ICICIBANK'],
            'PRICE': [2500, 3500, 1500, 1600, 900],
            'VOLUME': [1000000, 2000000, 1500000, 1800000, 2200000]
        }
        return pd.DataFrame(data)
    
    def test_filter_by_symbols_basic(self):
        """Test basic symbol filtering (Requirement 3.3)."""
        df = self.create_test_dataframe()
        symbols = ['RELIANCE', 'TCS']
        
        filtered_df = self.processor.filter_by_symbols(df, symbols)
        
        assert len(filtered_df) == 2
        assert set(filtered_df['SYMBOL'].tolist()) == {'RELIANCE', 'TCS'}
    
    def test_filter_by_symbols_case_insensitive(self):
        """Test case-insensitive symbol filtering (Requirement 8.3)."""
        df = self.create_test_dataframe()
        symbols = ['reliance', 'tcs']  # lowercase
        
        filtered_df = self.processor.filter_by_symbols(df, symbols)
        
        assert len(filtered_df) == 2
        assert set(filtered_df['SYMBOL'].tolist()) == {'RELIANCE', 'TCS'}
    
    def test_filter_by_symbols_mixed_case(self):
        """Test mixed case symbol filtering (Requirement 8.3)."""
        df = self.create_test_dataframe()
        symbols = ['Reliance', 'TcS', 'InFy']  # mixed case
        
        filtered_df = self.processor.filter_by_symbols(df, symbols)
        
        assert len(filtered_df) == 3
        assert set(filtered_df['SYMBOL'].tolist()) == {'RELIANCE', 'TCS', 'INFY'}
    
    def test_filter_by_symbols_preserves_columns(self):
        """Test that filtering preserves all columns (Requirement 3.4)."""
        df = self.create_test_dataframe()
        symbols = ['RELIANCE']
        
        filtered_df = self.processor.filter_by_symbols(df, symbols)
        
        assert list(filtered_df.columns) == list(df.columns)
        assert 'SYMBOL' in filtered_df.columns
        assert 'PRICE' in filtered_df.columns
        assert 'VOLUME' in filtered_df.columns
    
    def test_filter_by_symbols_no_matches(self):
        """Test filtering with no matching symbols."""
        df = self.create_test_dataframe()
        symbols = ['NONEXISTENT', 'FAKE']
        
        filtered_df = self.processor.filter_by_symbols(df, symbols)
        
        assert len(filtered_df) == 0
        assert list(filtered_df.columns) == list(df.columns)
    
    def test_filter_by_symbols_all_match(self):
        """Test filtering where all symbols match."""
        df = self.create_test_dataframe()
        symbols = ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'ICICIBANK']
        
        filtered_df = self.processor.filter_by_symbols(df, symbols)
        
        assert len(filtered_df) == 5
        assert len(filtered_df) == len(df)
    
    def test_filter_by_symbols_empty_list(self):
        """Test filtering with empty symbol list."""
        df = self.create_test_dataframe()
        symbols = []
        
        filtered_df = self.processor.filter_by_symbols(df, symbols)
        
        assert len(filtered_df) == 0
    
    def test_filter_by_symbols_missing_column(self):
        """Test that missing SYMBOL column raises ValueError."""
        df = pd.DataFrame({'PRICE': [2500, 3500], 'VOLUME': [1000000, 2000000]})
        symbols = ['RELIANCE']
        
        with pytest.raises(ValueError) as exc_info:
            self.processor.filter_by_symbols(df, symbols)
        
        assert "SYMBOL" in str(exc_info.value)
    
    def test_filter_by_symbols_single_symbol(self):
        """Test filtering with single symbol."""
        df = self.create_test_dataframe()
        symbols = ['RELIANCE']
        
        filtered_df = self.processor.filter_by_symbols(df, symbols)
        
        assert len(filtered_df) == 1
        assert filtered_df['SYMBOL'].iloc[0] == 'RELIANCE'


class TestDataProcessorSeparateByOptionType:
    """Test option type separation functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.processor = DataProcessor()
    
    def create_test_dataframe_with_options(self) -> pd.DataFrame:
        """Helper to create a test DataFrame with option types."""
        data = {
            'SYMBOL': ['RELIANCE', 'RELIANCE', 'TCS', 'TCS', 'INFY', 'INFY'],
            'OPTION_TYP': ['CE', 'PE', 'CE', 'PE', 'CE', 'PE'],
            'STRIKE_PR': [2500, 2500, 3500, 3500, 1500, 1500],
            'CLOSE': [50, 30, 60, 40, 45, 35]
        }
        return pd.DataFrame(data)
    
    def test_separate_by_option_type_basic(self):
        """Test basic option type separation (Requirements 3.5, 3.6)."""
        df = self.create_test_dataframe_with_options()
        
        calls_df, puts_df = self.processor.separate_by_option_type(df)
        
        assert len(calls_df) == 3
        assert len(puts_df) == 3
        assert all(calls_df['OPTION_TYP'] == 'CE')
        assert all(puts_df['OPTION_TYP'] == 'PE')
    
    def test_separate_by_option_type_preserves_columns(self):
        """Test that separation preserves all columns."""
        df = self.create_test_dataframe_with_options()
        
        calls_df, puts_df = self.processor.separate_by_option_type(df)
        
        assert list(calls_df.columns) == list(df.columns)
        assert list(puts_df.columns) == list(df.columns)
    
    def test_separate_by_option_type_only_calls(self):
        """Test separation with only Call options."""
        data = {
            'SYMBOL': ['RELIANCE', 'TCS'],
            'OPTION_TYP': ['CE', 'CE'],
            'STRIKE_PR': [2500, 3500],
            'CLOSE': [50, 60]
        }
        df = pd.DataFrame(data)
        
        calls_df, puts_df = self.processor.separate_by_option_type(df)
        
        assert len(calls_df) == 2
        assert len(puts_df) == 0
    
    def test_separate_by_option_type_only_puts(self):
        """Test separation with only Put options."""
        data = {
            'SYMBOL': ['RELIANCE', 'TCS'],
            'OPTION_TYP': ['PE', 'PE'],
            'STRIKE_PR': [2500, 3500],
            'CLOSE': [30, 40]
        }
        df = pd.DataFrame(data)
        
        calls_df, puts_df = self.processor.separate_by_option_type(df)
        
        assert len(calls_df) == 0
        assert len(puts_df) == 2
    
    def test_separate_by_option_type_empty_dataframe(self):
        """Test separation with empty DataFrame."""
        df = pd.DataFrame(columns=['SYMBOL', 'OPTION_TYP', 'STRIKE_PR', 'CLOSE'])
        
        calls_df, puts_df = self.processor.separate_by_option_type(df)
        
        assert len(calls_df) == 0
        assert len(puts_df) == 0
    
    def test_separate_by_option_type_missing_column(self):
        """Test that missing OPTION_TYP column raises ValueError."""
        df = pd.DataFrame({'SYMBOL': ['RELIANCE'], 'PRICE': [2500]})
        
        with pytest.raises(ValueError) as exc_info:
            self.processor.separate_by_option_type(df)
        
        assert "OPTION_TYP" in str(exc_info.value)
    
    def test_separate_by_option_type_with_other_types(self):
        """Test separation with other option types (should be excluded)."""
        data = {
            'SYMBOL': ['RELIANCE', 'TCS', 'INFY', 'HDFCBANK'],
            'OPTION_TYP': ['CE', 'PE', 'XX', 'YY'],
            'STRIKE_PR': [2500, 3500, 1500, 1600],
            'CLOSE': [50, 30, 45, 55]
        }
        df = pd.DataFrame(data)
        
        calls_df, puts_df = self.processor.separate_by_option_type(df)
        
        assert len(calls_df) == 1
        assert len(puts_df) == 1
        assert calls_df['SYMBOL'].iloc[0] == 'RELIANCE'
        assert puts_df['SYMBOL'].iloc[0] == 'TCS'
    
    def test_separate_by_option_type_preserves_data(self):
        """Test that separation preserves all data correctly."""
        df = self.create_test_dataframe_with_options()
        
        calls_df, puts_df = self.processor.separate_by_option_type(df)
        
        # Check that all CE rows are in calls_df
        expected_calls = df[df['OPTION_TYP'] == 'CE']
        pd.testing.assert_frame_equal(
            calls_df.reset_index(drop=True),
            expected_calls.reset_index(drop=True)
        )
        
        # Check that all PE rows are in puts_df
        expected_puts = df[df['OPTION_TYP'] == 'PE']
        pd.testing.assert_frame_equal(
            puts_df.reset_index(drop=True),
            expected_puts.reset_index(drop=True)
        )


class TestDataProcessorIntegration:
    """Test integration of multiple DataProcessor methods."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.processor = DataProcessor()
    
    def create_realistic_bhavcopy_csv(self) -> str:
        """Helper to create a realistic Bhavcopy CSV."""
        csv_content = """INSTRUMENT,SYMBOL,EXPIRY_DT,STRIKE_PR,OPTION_TYP,OPEN,HIGH,LOW,CLOSE,SETTLE_PR,CONTRACTS,VAL_INLAKH,OPEN_INT,CHG_IN_OI
OPTSTK,RELIANCE,28-DEC-2023,2500,CE,50.5,55.0,48.0,52.0,52.5,1000,520.0,50000,5000
OPTSTK,RELIANCE,28-DEC-2023,2500,PE,30.0,32.0,28.0,29.0,29.5,800,232.0,40000,3000
OPTSTK,TCS,28-DEC-2023,3500,CE,60.0,65.0,58.0,62.0,62.5,1200,744.0,60000,6000
OPTSTK,TCS,28-DEC-2023,3500,PE,40.0,42.0,38.0,39.0,39.5,900,351.0,45000,4000
OPTSTK,INFY,28-DEC-2023,1500,CE,45.0,48.0,43.0,46.0,46.5,1100,506.0,55000,5500
OPTSTK,INFY,28-DEC-2023,1500,PE,35.0,37.0,33.0,34.0,34.5,850,289.0,42500,4250
OPTSTK,HDFCBANK,28-DEC-2023,1600,CE,55.0,58.0,53.0,56.0,56.5,1300,728.0,65000,6500
OPTSTK,HDFCBANK,28-DEC-2023,1600,PE,45.0,47.0,43.0,44.0,44.5,1000,440.0,50000,5000"""
        return csv_content
    
    def test_full_pipeline(self):
        """Test complete pipeline: unzip -> parse -> filter -> separate."""
        # Create realistic CSV
        csv_content = self.create_realistic_bhavcopy_csv()
        
        # Create zip file
        zip_buffer = BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            zip_file.writestr("bhavcopy.csv", csv_content)
        zip_content = zip_buffer.getvalue()
        
        # Step 1: Unzip
        extracted_csv = self.processor.unzip_in_memory(zip_content)
        assert len(extracted_csv) > 0
        
        # Step 2: Parse
        df = self.processor.parse_csv(extracted_csv)
        assert len(df) == 8  # 4 symbols × 2 option types
        
        # Step 3: Filter
        symbols = ['RELIANCE', 'TCS']
        filtered_df = self.processor.filter_by_symbols(df, symbols)
        assert len(filtered_df) == 4  # 2 symbols × 2 option types
        
        # Step 4: Separate
        calls_df, puts_df = self.processor.separate_by_option_type(filtered_df)
        assert len(calls_df) == 2
        assert len(puts_df) == 2
        assert set(calls_df['SYMBOL'].tolist()) == {'RELIANCE', 'TCS'}
        assert set(puts_df['SYMBOL'].tolist()) == {'RELIANCE', 'TCS'}
    
    def test_pipeline_with_case_insensitive_filtering(self):
        """Test pipeline with case-insensitive symbol filtering."""
        csv_content = self.create_realistic_bhavcopy_csv()
        
        # Create zip file
        zip_buffer = BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            zip_file.writestr("bhavcopy.csv", csv_content)
        zip_content = zip_buffer.getvalue()
        
        # Process with lowercase symbols
        extracted_csv = self.processor.unzip_in_memory(zip_content)
        df = self.processor.parse_csv(extracted_csv)
        filtered_df = self.processor.filter_by_symbols(df, ['reliance', 'infy'])  # lowercase
        calls_df, puts_df = self.processor.separate_by_option_type(filtered_df)
        
        assert len(calls_df) == 2
        assert len(puts_df) == 2
        assert set(calls_df['SYMBOL'].tolist()) == {'RELIANCE', 'INFY'}
