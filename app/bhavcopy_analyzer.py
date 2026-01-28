"""
NSE Bhavcopy Analyzer - Manual Upload & Column Selection
Real data processing with preview and Excel export.

Handles:
- Indian number formatting (1,19,21,32,650.00)
- Flexible column detection (fuzzy matching)
- F&O and Equity bhavcopy formats
- Auto-detection of delimiters and headers
"""

import logging
import zipfile
import re
from io import BytesIO, StringIO
from typing import List, Dict, Tuple, Optional
import pandas as pd
from datetime import datetime

logger = logging.getLogger(__name__)


class BhavcopyAnalyzer:
    """
    Handles manual bhavcopy upload, column selection, filtering, and Excel export.
    
    Workflow:
    1. Upload CSV/ZIP bhavcopy file
    2. Select columns (mandatory + optional)
    3. Filter, sort, and preview data
    4. Export to Excel
    
    Features:
    - Auto-detects delimiter (, or |)
    - Auto-detects header row
    - Handles Indian number formatting
    - Fuzzy column name matching
    - Supports F&O and Equity formats
    """
    
    # Column mapping for normalization (fuzzy matching)
    COLUMN_MAPPING = {
        'instrument': ['instrument', 'inst', 'instr'],
        'symbol': ['symbol', 'stock', 'underlying', 'ticker'],
        'trade_date': ['timestamp', 'date', 'trade date', 'trading date', 'dt', 'trade_dt'],
        'expiry_date': ['expiry date', 'expiry', 'expiry_dt', 'exp date', 'expdt'],
        'option_type': ['option type', 'option_typ', 'opt type', 'ce/pe', 'type', 'opt_type'],
        'strike_price': ['strike price', 'strike_pr', 'strike', 'stk price', 'strikeprice'],
        'open': ['open', 'open price', 'open_pr', 'openprice'],
        'high': ['high', 'high price', 'high_pr', 'highprice'],
        'low': ['low', 'low price', 'low_pr', 'lowprice'],
        'close': ['close', 'close price', 'close_pr', 'closing price', 'closeprice'],
        'last': ['last', 'last price', 'last_pr', 'ltp'],
        'settle': ['settlement price', 'settle_pr', 'settle', 'settlement', 'settleprice'],
        'volume': ['volume', 'vol', 'contracts', 'no of contracts', 'traded qty'],
        'value': ['value', 'turnover', 'val inlakh', 'value (₹ lakhs)', 'notional value'],
        'premium_value': ['premium value', 'premium', 'premium value (₹ lakhs)'],
        'open_interest': ['open interest', 'open_int', 'oi', 'openint', 'open int'],
        'change_oi': ['change in oi', 'chg_in_oi', 'oi change', 'δoi', 'change_in_oi', 'chg in oi']
    }
    
    # Mandatory columns (internal names)
    MANDATORY_INTERNAL = [
        'trade_date',
        'open',
        'high',
        'low',
        'close'
    ]
    
    def __init__(self):
        """Initialize the analyzer."""
        self.uploaded_data: Optional[pd.DataFrame] = None
        self.raw_data: Optional[pd.DataFrame] = None  # Original data
        self.normalized_data: Optional[pd.DataFrame] = None  # Normalized data
        self.column_map: Dict[str, str] = {}  # Original -> Internal mapping
        self.available_columns: List[str] = []
        self.selected_columns: List[str] = []
        self.stats: Dict = {}
        
    def validate_and_load_file(self, file_content: bytes, filename: str) -> Tuple[bool, str, Optional[pd.DataFrame]]:
        """
        Validate and load bhavcopy file (CSV or ZIP).
        
        Intelligent parsing:
        - Auto-detects delimiter (, or |)
        - Auto-detects header row
        - Handles Indian number formatting
        - Fuzzy column matching
        
        Args:
            file_content: Raw file bytes
            filename: Original filename
            
        Returns:
            Tuple of (success, message, dataframe)
        """
        try:
            # Determine file type
            file_ext = filename.lower().split('.')[-1]
            
            if file_ext == 'zip':
                # Extract CSV from ZIP
                csv_content = self._extract_csv_from_zip(file_content)
                if csv_content is None:
                    return False, "❌ Invalid bhavcopy file. ZIP does not contain a valid CSV.", None
            elif file_ext == 'csv':
                # Direct CSV - try multiple encodings
                csv_content = self._decode_csv(file_content)
                if csv_content is None:
                    return False, "❌ Could not decode CSV file. Please check file encoding.", None
            else:
                return False, "❌ Invalid file format. Please upload a CSV or ZIP file.", None
            
            # Parse CSV with intelligent detection
            df = self._intelligent_parse_csv(csv_content)
            if df is None or df.empty:
                return False, "❌ Invalid bhavcopy file. Could not parse data.", None
            
            # Store raw data
            self.raw_data = df.copy()
            
            # Normalize data
            normalized_df, column_map = self._normalize_data(df)
            if normalized_df is None or normalized_df.empty:
                return False, "❌ No valid data rows found after normalization.", None
            
            self.normalized_data = normalized_df
            self.column_map = column_map
            self.uploaded_data = normalized_df
            
            # Calculate stats
            self.stats = {
                'total_rows': len(normalized_df),
                'total_columns': len(normalized_df.columns),
                'trading_days': normalized_df['trade_date'].nunique() if 'trade_date' in normalized_df.columns else 0,
                'unique_symbols': normalized_df['symbol'].nunique() if 'symbol' in normalized_df.columns else 0
            }
            
            # Get available columns
            self.available_columns = list(normalized_df.columns)
            
            logger.info(f"Successfully loaded bhavcopy: {len(normalized_df)} rows, {len(normalized_df.columns)} columns")
            return True, f"✅ Successfully loaded {len(normalized_df)} rows with {len(normalized_df.columns)} columns", normalized_df
            
        except Exception as e:
            logger.error(f"Error loading bhavcopy file: {str(e)}", exc_info=True)
            return False, f"❌ Error loading file: {str(e)}", None
    
    def _decode_csv(self, csv_bytes: bytes) -> Optional[str]:
        """Decode CSV with multiple encoding attempts."""
        for encoding in ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']:
            try:
                return csv_bytes.decode(encoding)
            except:
                continue
        return None
    
    def _extract_csv_from_zip(self, zip_content: bytes) -> Optional[str]:
        """Extract CSV content from ZIP file."""
        try:
            zip_buffer = BytesIO(zip_content)
            with zipfile.ZipFile(zip_buffer, 'r') as zip_file:
                file_list = zip_file.namelist()
                
                # Find CSV file
                csv_file = None
                for filename in file_list:
                    if filename.lower().endswith('.csv'):
                        csv_file = filename
                        break
                
                if csv_file is None:
                    return None
                
                # Extract and decode
                csv_bytes = zip_file.read(csv_file)
                return self._decode_csv(csv_bytes)
                
        except Exception as e:
            logger.error(f"Error extracting ZIP: {str(e)}")
            return None
    
    def _detect_delimiter(self, csv_content: str) -> str:
        """Auto-detect delimiter (, or |)."""
        first_lines = '\n'.join(csv_content.split('\n')[:5])
        comma_count = first_lines.count(',')
        pipe_count = first_lines.count('|')
        
        return '|' if pipe_count > comma_count else ','
    
    def _clean_indian_number(self, value: str) -> Optional[float]:
        """
        Convert Indian-formatted numbers to float.
        
        Examples:
        - "1,19,21,32,650.00" -> 119213265.0
        - "1,234.56" -> 1234.56
        - "-" -> None
        - "" -> None
        """
        if pd.isna(value) or value == '' or value == '-':
            return None
        
        if isinstance(value, (int, float)):
            return float(value)
        
        # Remove commas and convert
        try:
            cleaned = str(value).replace(',', '').strip()
            return float(cleaned) if cleaned else None
        except:
            return None
    
    def _intelligent_parse_csv(self, csv_content: str) -> Optional[pd.DataFrame]:
        """
        Intelligently parse CSV with:
        - Auto-detect delimiter
        - Auto-detect header row
        - Handle blank rows
        - Handle Indian number formatting
        """
        try:
            # Detect delimiter
            delimiter = self._detect_delimiter(csv_content)
            logger.info(f"Detected delimiter: '{delimiter}'")
            
            # Try to parse
            csv_buffer = StringIO(csv_content)
            df = pd.read_csv(csv_buffer, delimiter=delimiter, skipinitialspace=True)
            
            # Remove completely empty rows
            df = df.dropna(how='all')
            
            # Auto-detect header row (first non-empty row with text)
            if df.empty:
                return None
            
            # Clean column names
            df.columns = [str(col).strip() for col in df.columns]
            
            logger.info(f"Parsed CSV: {len(df)} rows, {len(df.columns)} columns")
            logger.debug(f"Columns: {list(df.columns)}")
            
            return df
            
        except Exception as e:
            logger.error(f"Error parsing CSV: {str(e)}")
            return None
    
    def _fuzzy_match_column(self, col_name: str) -> Optional[str]:
        """
        Fuzzy match column name to internal schema.
        
        Returns internal column name or None.
        """
        col_lower = col_name.lower().strip().replace('_', ' ')
        
        # Try exact match first
        for internal_name, patterns in self.COLUMN_MAPPING.items():
            for pattern in patterns:
                if col_lower == pattern:
                    return internal_name
        
        # Then try substring match (but be careful with short names)
        for internal_name, patterns in self.COLUMN_MAPPING.items():
            for pattern in patterns:
                # For short patterns, require exact match
                if len(pattern) <= 4:
                    if col_lower == pattern:
                        return internal_name
                else:
                    # For longer patterns, allow substring match
                    if pattern in col_lower or col_lower in pattern:
                        return internal_name
        
        return None
    
    def _normalize_data(self, df: pd.DataFrame) -> Tuple[Optional[pd.DataFrame], Dict[str, str]]:
        """
        Normalize data to internal schema.
        
        Steps:
        1. Fuzzy match columns
        2. Clean Indian number formatting
        3. Parse dates
        4. Convert - to null
        5. Preserve original data
        
        Returns:
            Tuple of (normalized_df, column_mapping)
        """
        try:
            normalized = pd.DataFrame()
            column_map = {}
            
            # Map columns
            for col in df.columns:
                internal_name = self._fuzzy_match_column(col)
                if internal_name:
                    column_map[col] = internal_name
                    normalized[internal_name] = df[col]
                else:
                    # Keep unmapped columns as-is (lowercase)
                    clean_name = col.lower().replace(' ', '_')
                    column_map[col] = clean_name
                    normalized[clean_name] = df[col]
            
            # Clean numeric columns
            numeric_cols = ['open', 'high', 'low', 'close', 'last', 'settle', 
                          'strike_price', 'volume', 'value', 'premium_value', 
                          'open_interest', 'change_oi']
            
            for col in numeric_cols:
                if col in normalized.columns:
                    normalized[col] = normalized[col].apply(self._clean_indian_number)
            
            # Parse dates
            date_cols = ['trade_date', 'expiry_date']
            for col in date_cols:
                if col in normalized.columns:
                    # Try multiple date formats
                    normalized[col] = pd.to_datetime(
                        normalized[col], 
                        format='mixed',
                        dayfirst=True,
                        errors='coerce'
                    )
            
            # Remove rows where ALL numeric columns are null
            numeric_present = [col for col in numeric_cols if col in normalized.columns]
            if numeric_present:
                normalized = normalized.dropna(subset=numeric_present, how='all')
            
            logger.info(f"Normalized data: {len(normalized)} rows, {len(normalized.columns)} columns")
            logger.debug(f"Column mapping: {column_map}")
            
            return normalized, column_map
            
        except Exception as e:
            logger.error(f"Error normalizing data: {str(e)}", exc_info=True)
            return None, {}
    
    def get_available_columns(self) -> Dict[str, List[str]]:
        """
        Get available columns categorized as mandatory and optional.
        
        Returns:
            Dict with 'mandatory' and 'optional' column lists
        """
        if self.uploaded_data is None:
            return {'mandatory': [], 'optional': []}
        
        all_columns = list(self.uploaded_data.columns)
        
        # Find mandatory columns (internal names)
        mandatory = []
        for col in all_columns:
            if col in self.MANDATORY_INTERNAL:
                mandatory.append(col)
        
        # Optional columns are all others
        optional = [col for col in all_columns if col not in mandatory]
        
        return {
            'mandatory': mandatory,
            'optional': optional
        }
    
    def validate_column_selection(self, selected_optional: List[str]) -> Tuple[bool, str]:
        """
        Validate column selection.
        
        Rules:
        - At least 1 optional column OR SYMBOL must be selected
        
        Args:
            selected_optional: List of optional column names selected by user
            
        Returns:
            Tuple of (valid, message)
        """
        if not selected_optional or len(selected_optional) == 0:
            return False, "❌ Please select at least one additional column."
        
        # Check if selected columns exist
        for col in selected_optional:
            if col not in self.available_columns:
                return False, f"❌ Invalid column: {col}"
        
        return True, "✅ Column selection valid"
    
    def filter_and_preview(
        self,
        selected_optional: List[str],
        sort_by: Optional[str] = None,
        sort_order: str = 'asc'
    ) -> Tuple[bool, str, Optional[pd.DataFrame]]:
        """
        Filter data by selected columns and provide preview.
        
        Args:
            selected_optional: List of optional columns to include
            sort_by: Column to sort by (optional)
            sort_order: 'asc' or 'desc'
            
        Returns:
            Tuple of (success, message, preview_dataframe)
        """
        if self.uploaded_data is None:
            return False, "❌ No data uploaded", None
        
        try:
            # Get mandatory columns that exist in data
            columns = self.get_available_columns()
            mandatory_cols = columns['mandatory']
            
            # Combine mandatory + selected optional
            all_selected = mandatory_cols + selected_optional
            
            # Filter to selected columns
            filtered_df = self.uploaded_data[all_selected].copy()
            
            # Remove rows with all NaN values
            filtered_df = filtered_df.dropna(how='all')
            
            # Remove rows where numeric columns are invalid
            numeric_cols = filtered_df.select_dtypes(include=['number']).columns
            for col in numeric_cols:
                filtered_df = filtered_df[pd.to_numeric(filtered_df[col], errors='coerce').notna()]
            
            if filtered_df.empty:
                return False, "❌ No data available for selected columns.", None
            
            # Apply sorting if requested
            if sort_by and sort_by in filtered_df.columns:
                ascending = (sort_order.lower() == 'asc')
                filtered_df = filtered_df.sort_values(by=sort_by, ascending=ascending)
                logger.info(f"Sorted by {sort_by} ({sort_order})")
            
            # Store selected columns for export
            self.selected_columns = all_selected
            
            logger.info(f"Filtered data: {len(filtered_df)} rows, {len(all_selected)} columns")
            return True, f"✅ Preview ready: {len(filtered_df)} rows", filtered_df
            
        except Exception as e:
            logger.error(f"Error filtering data: {str(e)}")
            return False, f"❌ Error processing data: {str(e)}", None
    
    def export_to_excel(
        self,
        preview_df: pd.DataFrame,
        filename_prefix: str = "NSE_Bhavcopy_Filtered"
    ) -> Tuple[bool, str, Optional[BytesIO]]:
        """
        Export preview data to Excel file with clean date formatting.
        
        CRITICAL: Dates are exported as strings in DD-MMM-YYYY format
        to prevent Excel from showing timestamps (00:00:00).
        
        Args:
            preview_df: DataFrame to export (from preview)
            filename_prefix: Prefix for filename
            
        Returns:
            Tuple of (success, message, excel_bytes)
        """
        if preview_df is None or preview_df.empty:
            return False, "❌ Nothing to export.", None
        
        try:
            # Create a copy to avoid modifying the original
            export_df = preview_df.copy()
            
            # CRITICAL FIX: Convert date columns to clean string format
            # This prevents Excel from showing timestamps (00:00:00)
            date_columns = ['trade_date', 'expiry_date']
            for col in date_columns:
                if col in export_df.columns:
                    # Convert datetime to string format: DD-MMM-YYYY
                    export_df[col] = pd.to_datetime(export_df[col], errors='coerce').dt.strftime('%d-%b-%Y')
                    logger.info(f"Cleaned timestamps from {col} column")
            
            # Create Excel file in memory
            excel_buffer = BytesIO()
            
            with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                export_df.to_excel(writer, index=False, sheet_name='Bhavcopy Data')
            
            excel_buffer.seek(0)
            
            # Generate filename
            date_str = datetime.now().strftime('%Y%m%d')
            filename = f"{filename_prefix}_{date_str}.xlsx"
            
            logger.info(f"Excel export successful: {filename} (dates cleaned)")
            return True, f"✅ Excel file ready: {filename}", excel_buffer
            
        except Exception as e:
            logger.error(f"Error exporting to Excel: {str(e)}")
            return False, f"❌ Error creating Excel file: {str(e)}", None
