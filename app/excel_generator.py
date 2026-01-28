"""
Excel Generator Component for NSE F&O Bhavcopy Processor.

This module handles creation of Excel workbooks with separate sheets for
Call and Put options. Implements in-memory file generation without disk I/O.
"""

import logging
from io import BytesIO
from typing import Optional
import pandas as pd
import numpy as np
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.styles import Font, PatternFill, Alignment

logger = logging.getLogger(__name__)


class ExcelGenerator:
    """
    Handles creation of Excel workbooks with filtered Bhavcopy data.
    
    Features:
    - Two worksheets: "Calls" and "Puts"
    - Preserves all columns from filtered data
    - Includes summary information (counts)
    - In-memory file generation (no disk I/O)
    """
    
    def format_date_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Convert date columns to clean string format (DD-MMM-YYYY) without timestamps.
        
        Args:
            df: DataFrame with potential date columns
        
        Returns:
            DataFrame with formatted date columns
        
        Requirements:
            - 4.8: Convert date columns to clean string format
            - 4.9: Ensure no timestamps (00:00:00) in Excel cells
            - 4.10: Apply formatting to EXPIRY_DT, TIMESTAMP, and other date fields
            - 9.1-9.5: Date formatting requirements
        """
        if df.empty:
            return df
        
        # Common date column names in NSE Bhavcopy
        date_columns = ['EXPIRY_DT', 'TIMESTAMP', 'TRADE_DATE', 'DATE']
        
        # Find date columns that exist in the DataFrame
        existing_date_cols = [col for col in date_columns if col in df.columns]
        
        if not existing_date_cols:
            logger.debug("No standard date columns found to format")
            return df
        
        logger.info(f"Formatting date columns: {existing_date_cols}")
        
        for col in existing_date_cols:
            try:
                # Convert to datetime then to string format DD-MMM-YYYY
                df[col] = pd.to_datetime(df[col], errors='coerce').dt.strftime('%d-%b-%Y')
                logger.debug(f"Formatted {col} to DD-MMM-YYYY format")
            except Exception as e:
                logger.warning(f"Failed to format column {col}: {str(e)}. Preserving original values.")
                # Keep original values if conversion fails
                continue
        
        return df
    
    def create_workbook(self, calls_df: pd.DataFrame, puts_df: pd.DataFrame) -> BytesIO:
        """
        Create Excel workbook with two sheets: "Calls" and "Puts".
        
        Args:
            calls_df: DataFrame containing Call options (OPTION_TYP = 'CE')
            puts_df: DataFrame containing Put options (OPTION_TYP = 'PE')
        
        Returns:
            In-memory Excel file as BytesIO object
        
        Raises:
            ValueError: If workbook creation fails
        
        Requirements:
            - 4.1: Create Excel workbook with two worksheets
            - 4.2: Name first worksheet "Calls"
            - 4.3: Name second worksheet "Puts"
            - 4.4: Populate Calls worksheet with CE rows
            - 4.5: Populate Puts worksheet with PE rows
            - 4.6: Preserve column headers from original CSV
            - 4.7: Make file available for download
            - 4.8-4.10: Date formatting without timestamps
            - 8.5: Include summary showing counts
        """
        try:
            logger.info(f"Creating Excel workbook with {len(calls_df)} Calls and {len(puts_df)} Puts")
            
            # Format date columns to remove timestamps
            logger.info("Cleaning timestamps from date columns...")
            calls_df = self.format_date_columns(calls_df.copy())
            puts_df = self.format_date_columns(puts_df.copy())
            
            # Create new workbook
            wb = Workbook()
            
            # Remove default sheet
            if 'Sheet' in wb.sheetnames:
                wb.remove(wb['Sheet'])
            
            # Create "Calls" worksheet
            calls_sheet = wb.create_sheet("Calls", 0)
            self._populate_worksheet(calls_sheet, calls_df, "Call")
            
            # Create "Puts" worksheet
            puts_sheet = wb.create_sheet("Puts", 1)
            self._populate_worksheet(puts_sheet, puts_df, "Put")
            
            # Add summary information
            self.add_summary_info(wb, len(calls_df), len(puts_df))
            
            # Save workbook to BytesIO
            excel_buffer = BytesIO()
            wb.save(excel_buffer)
            excel_buffer.seek(0)  # Reset pointer to beginning
            
            logger.info("Excel workbook created successfully")
            return excel_buffer
        except Exception as e:
            logger.error(f"Error creating Excel workbook: {str(e)}")
            raise ValueError(f"Failed to create Excel file: {str(e)}")
    
    def _populate_worksheet(self, worksheet, df: pd.DataFrame, option_type: str) -> None:
        """
        Populate worksheet with DataFrame data and headers.
        
        Args:
            worksheet: openpyxl worksheet object
            df: DataFrame with filtered data
            option_type: Type of option ("Call" or "Put") for logging
        
        Raises:
            ValueError: If worksheet population fails
        """
        try:
            logger.debug(f"Populating {option_type} worksheet with {len(df)} rows")
            
            # Identify date and OHLC columns for special formatting (case-insensitive)
            date_columns = ['EXPIRY_DT', 'TIMESTAMP', 'TRADE_DATE', 'DATE', 'expiry_date', 'trade_date', 'expiry_dt', 'timestamp']
            ohlc_columns = ['OPEN', 'HIGH', 'LOW', 'CLOSE', 'SETTLE_PR', 'open', 'high', 'low', 'close', 'settle_pr']
            
            # If DataFrame is empty, add headers only
            if df.empty:
                logger.warning(f"No {option_type} options found - adding headers only")
                # Add column headers
                for col_idx, column_name in enumerate(df.columns, start=1):
                    cell = worksheet.cell(row=1, column=col_idx, value=column_name)
                    # Style header
                    cell.font = Font(bold=True)
                    cell.fill = PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")
                    cell.alignment = Alignment(horizontal="center", vertical="center")
                return
            
            # Get column names for formatting logic
            column_names = list(df.columns)
            
            # Write headers first
            for col_idx, column_name in enumerate(column_names, start=1):
                cell = worksheet.cell(row=1, column=col_idx, value=column_name)
                cell.font = Font(bold=True)
                cell.fill = PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")
                cell.alignment = Alignment(horizontal="center", vertical="center")
            
            # Write data rows
            for row_idx in range(len(df)):
                for col_idx, column_name in enumerate(column_names, start=1):
                    # Get value from DataFrame
                    value = df.iloc[row_idx, col_idx - 1]
                    cell = worksheet.cell(row=row_idx + 2, column=col_idx, value=value)
                    
                    # Apply formatting based on column type
                    column_name_lower = column_name.lower() if isinstance(column_name, str) else str(column_name).lower()
                    
                    # Check if it's a date column
                    is_date_column = (column_name in date_columns or 
                                    column_name_lower in [c.lower() for c in date_columns])
                    
                    # Check if it's an OHLC column
                    is_ohlc_column = (column_name in ohlc_columns or 
                                    column_name_lower in [c.lower() for c in ohlc_columns])
                    
                    # Check if value is numeric (including numpy types)
                    is_numeric = (isinstance(value, (int, float, np.integer, np.floating)) and 
                                not pd.isna(value))
                    
                    # Apply formatting
                    if is_date_column:
                        # Bold and center dates
                        cell.font = Font(bold=True)
                        cell.alignment = Alignment(horizontal="center", vertical="center")
                    elif is_ohlc_column or is_numeric:
                        # Center-align OHLC columns and all numeric values
                        cell.alignment = Alignment(horizontal="center", vertical="center")
            
            # Auto-adjust column widths
            self._auto_adjust_columns(worksheet)
            
            logger.debug(f"{option_type} worksheet populated successfully")
        except Exception as e:
            logger.error(f"Error populating {option_type} worksheet: {str(e)}")
            raise ValueError(f"Failed to populate {option_type} worksheet: {str(e)}")
    
    def _auto_adjust_columns(self, worksheet) -> None:
        """
        Auto-adjust column widths based on content.
        
        Args:
            worksheet: openpyxl worksheet object
        """
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            
            for cell in column:
                try:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                except:
                    pass
            
            # Set column width with some padding
            adjusted_width = min(max_length + 2, 50)  # Cap at 50 characters
            worksheet.column_dimensions[column_letter].width = adjusted_width
    
    def add_summary_info(self, workbook: Workbook, calls_count: int, puts_count: int) -> None:
        """
        Add summary information to workbook metadata.
        
        Args:
            workbook: openpyxl Workbook object
            calls_count: Number of Call options
            puts_count: Number of Put options
        
        Requirements:
            - 8.5: Include summary showing count of Call and Put options
        """
        # Add summary as workbook properties
        workbook.properties.title = "NSE F&O Bhavcopy - Filtered Data"
        workbook.properties.subject = f"Calls: {calls_count}, Puts: {puts_count}"
        workbook.properties.description = (
            f"Filtered NSE F&O Bhavcopy data. "
            f"Total Call options: {calls_count}, Total Put options: {puts_count}"
        )
        
        logger.info(f"Added summary info: {calls_count} Calls, {puts_count} Puts")
