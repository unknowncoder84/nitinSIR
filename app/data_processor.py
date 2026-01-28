"""
Data Processor Component for NSE F&O Bhavcopy Processor.

This module handles extraction, filtering, and organization of Bhavcopy data.
Implements in-memory processing without disk I/O.
"""

import logging
import zipfile
from io import BytesIO, StringIO
from typing import List, Tuple
import pandas as pd

logger = logging.getLogger(__name__)


class DataProcessor:
    """
    Handles extraction, filtering, and organization of Bhavcopy data.
    
    Features:
    - In-memory zip extraction (no disk I/O)
    - CSV parsing with encoding handling
    - Case-insensitive symbol filtering
    - Option type separation (CE/PE)
    """
    
    def unzip_in_memory(self, zip_content: bytes) -> str:
        """
        Extract CSV content from zip file without disk I/O.
        
        Args:
            zip_content: Zip file content as bytes
        
        Returns:
            CSV content as string
        
        Raises:
            ValueError: If zip file is corrupted or doesn't contain CSV
        
        Requirements:
            - 3.1: Unzip file in memory without writing to disk
        """
        try:
            # Create BytesIO object from zip content
            zip_buffer = BytesIO(zip_content)
            
            # Open zip file from memory
            with zipfile.ZipFile(zip_buffer, 'r') as zip_file:
                # Get list of files in zip
                file_list = zip_file.namelist()
                logger.debug(f"Files in zip: {file_list}")
                
                if not file_list:
                    raise ValueError("Zip file is empty")
                
                # Find CSV file (should be the only file or first .csv file)
                csv_filename = None
                for filename in file_list:
                    if filename.lower().endswith('.csv'):
                        csv_filename = filename
                        break
                
                if csv_filename is None:
                    # If no .csv extension found, try the first file
                    csv_filename = file_list[0]
                    logger.warning(f"No .csv file found, using first file: {csv_filename}")
                
                # Extract and decode CSV content
                csv_bytes = zip_file.read(csv_filename)
                
                # Try different encodings
                for encoding in ['utf-8', 'latin-1', 'cp1252']:
                    try:
                        csv_content = csv_bytes.decode(encoding)
                        logger.info(f"Successfully decoded CSV with {encoding} encoding ({len(csv_content)} characters)")
                        return csv_content
                    except UnicodeDecodeError:
                        logger.debug(f"Failed to decode with {encoding}")
                        continue
                
                # If all encodings fail, use utf-8 with error handling
                csv_content = csv_bytes.decode('utf-8', errors='replace')
                logger.warning("Decoded CSV with error replacement")
                return csv_content
                
        except zipfile.BadZipFile as e:
            logger.error(f"Corrupted zip file: {str(e)}")
            raise ValueError(f"Corrupted zip file: {str(e)}")
        except Exception as e:
            logger.error(f"Error extracting zip file: {str(e)}")
            raise ValueError(f"Error extracting zip file: {str(e)}")
    
    def parse_csv(self, csv_content: str) -> pd.DataFrame:
        """
        Parse CSV string into pandas DataFrame.
        
        Args:
            csv_content: CSV content as string
        
        Returns:
            DataFrame with all Bhavcopy columns
        
        Raises:
            ValueError: If CSV parsing fails
        
        Requirements:
            - 3.2: Parse CSV with appropriate encoding
        """
        try:
            # Use StringIO to read CSV from string
            csv_buffer = StringIO(csv_content)
            
            # Parse CSV with pandas
            df = pd.read_csv(csv_buffer)
            
            logger.info(f"Parsed CSV: {len(df)} rows, {len(df.columns)} columns")
            logger.debug(f"Columns: {list(df.columns)}")
            
            return df
            
        except Exception as e:
            logger.error(f"Error parsing CSV: {str(e)}")
            raise ValueError(f"Error parsing CSV: {str(e)}")
    
    def filter_by_symbols(self, df: pd.DataFrame, symbols: List[str]) -> pd.DataFrame:
        """
        Filter DataFrame to rows matching symbol list (case-insensitive).
        
        Args:
            df: DataFrame with Bhavcopy data
            symbols: List of symbols to filter (should be uppercase)
        
        Returns:
            Filtered DataFrame containing only matching symbols
        
        Raises:
            ValueError: If SYMBOL column is missing
        
        Requirements:
            - 3.3: Match rows where symbol column matches any symbol from list
            - 3.4: Preserve all columns from original CSV
            - 8.3: Perform case-insensitive symbol matching
        """
        # Check if SYMBOL column exists
        if 'SYMBOL' not in df.columns:
            logger.error(f"SYMBOL column not found. Available columns: {list(df.columns)}")
            raise ValueError("SYMBOL column not found in Bhavcopy data")
        
        # Convert symbols to uppercase for case-insensitive matching
        symbols_upper = [s.upper() for s in symbols]
        
        # Convert DataFrame SYMBOL column to uppercase for comparison
        df_symbols_upper = df['SYMBOL'].str.upper()
        
        # Filter rows where SYMBOL matches any symbol in the list
        filtered_df = df[df_symbols_upper.isin(symbols_upper)].copy()
        
        logger.info(f"Filtered {len(filtered_df)} rows from {len(df)} total rows")
        logger.debug(f"Matching symbols found: {filtered_df['SYMBOL'].unique().tolist()}")
        
        return filtered_df
    
    def separate_by_option_type(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Separate data into Call and Put options.
        
        Args:
            df: DataFrame with filtered Bhavcopy data
        
        Returns:
            Tuple of (calls_df, puts_df) where:
            - calls_df contains rows with OPTION_TYP = 'CE'
            - puts_df contains rows with OPTION_TYP = 'PE'
        
        Raises:
            ValueError: If OPTION_TYP column is missing
        
        Requirements:
            - 3.5: Identify Option_Type field containing CE or PE values
            - 3.6: Identify Strike_Price field
        """
        # Check if OPTION_TYP column exists
        if 'OPTION_TYP' not in df.columns:
            logger.error(f"OPTION_TYP column not found. Available columns: {list(df.columns)}")
            raise ValueError("OPTION_TYP column not found in Bhavcopy data")
        
        # Separate Call options (CE)
        calls_df = df[df['OPTION_TYP'] == 'CE'].copy()
        
        # Separate Put options (PE)
        puts_df = df[df['OPTION_TYP'] == 'PE'].copy()
        
        logger.info(f"Separated options: {len(calls_df)} Calls (CE), {len(puts_df)} Puts (PE)")
        
        # Log if there are rows with other option types
        other_types = df[~df['OPTION_TYP'].isin(['CE', 'PE'])]
        if len(other_types) > 0:
            logger.warning(f"Found {len(other_types)} rows with other option types: {other_types['OPTION_TYP'].unique().tolist()}")
        
        return calls_df, puts_df
