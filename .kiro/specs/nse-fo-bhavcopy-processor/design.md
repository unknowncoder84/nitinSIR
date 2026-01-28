# Design Document: NSE F&O Bhavcopy Processor

## Overview

The NSE F&O Bhavcopy Processor is a web application that automates the retrieval, filtering, and formatting of NSE Futures & Options Bhavcopy data. The system consists of a Python backend that handles data processing and a web frontend that provides a clean user interface.

The application workflow:
1. User uploads a file containing stock symbols
2. User triggers the fetch operation
3. Backend constructs the NSE Bhavcopy URL for the current date
4. Backend downloads and unzips the Bhavcopy file in memory
5. Backend filters data to match uploaded symbols
6. Backend generates an Excel file with separate tabs for Calls and Puts
7. User downloads the generated Excel file

The design emphasizes resilience (handling NSE server restrictions and trading holidays), in-memory processing (no disk I/O), and a clean separation between frontend and backend concerns.

## Architecture

### High-Level Architecture

```mermaid
graph TB
    User[User Browser]
    Frontend[Frontend Layer<br/>HTML/CSS/JavaScript]
    Backend[Backend API<br/>Python Flask/FastAPI]
    NSE[NSE Archive Server]
    
    User -->|Upload Symbols| Frontend
    User -->|Trigger Fetch| Frontend
    Frontend -->|POST /upload| Backend
    Frontend -->|POST /process| Backend
    Backend -->|HTTP GET| NSE
    Backend -->|Return Excel| Frontend
    Frontend -->|Download| User
    
    subgraph "Backend Components"
        FileHandler[File Handler]
        BhavcopyFetcher[Bhavcopy Fetcher]
        DataProcessor[Data Processor]
        ExcelGenerator[Excel Generator]
    end
    
    Backend --> FileHandler
    Backend --> BhavcopyFetcher
    Backend --> DataProcessor
    Backend --> ExcelGenerator
```

### Component Responsibilities

**Frontend Layer:**
- File upload interface with dark-themed professional design
- Real-time processing console showing operation logs
- Progress indication during processing
- Download trigger for generated Excel file
- Error message display

**Backend API:**
- RESTful endpoints for file upload and processing
- Orchestration of processing pipeline
- Session management for uploaded symbols

**File Handler:**
- Validates uploaded files (.txt, .csv)
- Parses and normalizes stock symbols
- Returns list of uppercase, trimmed symbols

**Bhavcopy Fetcher:**
- Constructs NSE archive URLs with date formatting
- Implements retry logic with exponential backoff
- Handles trading holiday fallback (up to 7 days)
- Manages HTTP headers to avoid blocking

**Data Processor:**
- Unzips Bhavcopy archive in memory
- Parses CSV data with appropriate encoding
- Filters rows matching uploaded symbols
- Separates data by option type (CE/PE)
- Formats date columns to clean string format before Excel generation

**Excel Generator:**
- Creates Excel workbook with openpyxl
- Populates "Calls" and "Puts" worksheets
- Preserves column headers and data formatting
- Formats date columns to clean string format (DD-MMM-YYYY) without timestamps
- Returns in-memory Excel file for download

## Components and Interfaces

### 1. File Handler Component

**Purpose:** Validate and parse uploaded symbol files

**Interface:**
```python
class FileHandler:
    def validate_file(file: UploadedFile) -> ValidationResult:
        """
        Validates file format and content
        Returns: ValidationResult with success flag and error message
        """
    
    def parse_symbols(file: UploadedFile) -> List[str]:
        """
        Extracts symbols from file, normalizes to uppercase, removes whitespace
        Returns: List of normalized symbol strings
        """
```

**Implementation Notes:**
- Support both .txt (one symbol per line) and .csv (first column) formats
- Handle various encodings (UTF-8, ASCII)
- Reject empty files or files with no valid symbols
- Remove duplicates from symbol list

### 2. Bhavcopy Fetcher Component

**Purpose:** Retrieve F&O Bhavcopy files from NSE archive

**Interface:**
```python
class BhavcopyFetcher:
    def construct_url(date: datetime) -> str:
        """
        Constructs NSE archive URL for given date
        Format: https://nsearchives.nseindia.com/content/fo/fo[DDMMMYYYY]bhav.csv.zip
        Returns: URL string
        """
    
    def fetch_bhavcopy(date: datetime, max_retries: int = 3) -> bytes:
        """
        Downloads Bhavcopy zip file with retry logic
        Returns: Zip file content as bytes
        Raises: FetchError if all retries fail
        """
    
    def fetch_latest_available(start_date: datetime, max_days_back: int = 7) -> Tuple[bytes, datetime]:
        """
        Attempts to fetch Bhavcopy, falling back to previous days
        Returns: Tuple of (zip content, actual date retrieved)
        Raises: FetchError if no file found within max_days_back
        """
    
    def get_request_headers() -> Dict[str, str]:
        """
        Returns HTTP headers to mimic browser request
        Includes User-Agent, Referer, Accept headers
        """
```

**Implementation Notes:**
- Use requests library with session for connection pooling
- Implement exponential backoff: 1s, 2s, 4s delays
- Log all HTTP requests and responses
- User-Agent: Chrome browser string
- Handle HTTP status codes: 200 (success), 404 (not found), 403 (forbidden)

### 3. Data Processor Component

**Purpose:** Extract, filter, and organize Bhavcopy data

**Interface:**
```python
class DataProcessor:
    def unzip_in_memory(zip_content: bytes) -> str:
        """
        Extracts CSV content from zip file without disk I/O
        Returns: CSV content as string
        """
    
    def parse_csv(csv_content: str) -> pd.DataFrame:
        """
        Parses CSV string into pandas DataFrame
        Returns: DataFrame with all Bhavcopy columns
        """
    
    def filter_by_symbols(df: pd.DataFrame, symbols: List[str]) -> pd.DataFrame:
        """
        Filters DataFrame to rows matching symbol list (case-insensitive)
        Returns: Filtered DataFrame
        """
    
    def separate_by_option_type(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Separates data into Call and Put options
        Returns: Tuple of (calls_df, puts_df)
        """
```

**Implementation Notes:**
- Use zipfile module for in-memory extraction
- Use pandas for CSV parsing and filtering
- Assume SYMBOL column exists in Bhavcopy CSV
- Assume OPTION_TYP column contains 'CE' or 'PE' values
- Handle missing or malformed data gracefully

### 4. Excel Generator Component

**Purpose:** Create downloadable Excel file with formatted data

**Interface:**
```python
class ExcelGenerator:
    def create_workbook(calls_df: pd.DataFrame, puts_df: pd.DataFrame) -> BytesIO:
        """
        Creates Excel workbook with two sheets: "Calls" and "Puts"
        Applies date formatting to remove timestamps
        Returns: In-memory Excel file as BytesIO
        """
    
    def format_date_columns(df: pd.DataFrame) -> pd.DataFrame:
        """
        Converts date columns to clean string format (DD-MMM-YYYY)
        Removes timestamps from date fields
        Returns: DataFrame with formatted date columns
        """
    
    def add_summary_info(workbook: Workbook, calls_count: int, puts_count: int) -> None:
        """
        Adds summary information to workbook metadata
        """
```

**Implementation Notes:**
- Use openpyxl for Excel generation
- Format date columns using: `df['column'] = pd.to_datetime(df['column']).dt.strftime('%d-%b-%Y')`
- Apply date formatting to: EXPIRY_DT, TIMESTAMP, and any other detected date columns
- Preserve all columns from filtered data
- Include column headers in both sheets
- Return BytesIO object for direct download without disk I/O
- Log date formatting operations for debugging

### 5. Backend API Component

**Purpose:** Expose HTTP endpoints for frontend interaction

**Endpoints:**

```python
POST /api/upload
    Request: multipart/form-data with file
    Response: {"session_id": str, "symbol_count": int}
    
POST /api/process
    Request: {"session_id": str}
    Response: Excel file (application/vnd.openxmlformats-officedocument.spreadsheetml.sheet)
    Headers: Content-Disposition: attachment; filename="bhavcopy_filtered.xlsx"
    
GET /api/status/{session_id}
    Response: {"status": "processing" | "complete" | "error", "message": str}
```

**Implementation Notes:**
- Use Flask or FastAPI framework
- Store uploaded symbols in server-side session (in-memory or Redis)
- Implement CORS headers for frontend access
- Return appropriate HTTP status codes
- Stream Excel file response for large files

### 6. Frontend Component

**Purpose:** Provide user interface for file upload and download

**Structure:**
```
index.html
├── File Upload Section
│   ├── File input (accept=".txt,.csv")
│   └── Upload button
├── Process Section
│   ├── Process button
│   └── Progress indicator
├── Processing Console Section
│   ├── Real-time log display
│   └── Operation status messages
├── Download Section
│   └── Download button (shown after processing)
└── Error Display Section
```

**JavaScript Functionality:**
- Handle file upload via FormData
- Display progress bar during processing
- Show real-time processing logs in console ("Fetching from NSE...", "Cleaning Timestamps...", "Generating Excel...")
- Poll status endpoint for long-running operations
- Trigger file download on completion
- Display error messages from backend
- Update processing console with operation status

**Styling:**
- Dark-themed professional dashboard design
- Responsive layout for desktop and tablet
- Clear visual feedback for each state (idle, uploading, processing, complete, error)
- Processing console with real-time log display
- Modern card-based layout with smooth animations

## Data Models

### Symbol File Format

**Text Format (.txt):**
```
RELIANCE
TCS
INFY
HDFCBANK
```

**CSV Format (.csv):**
```
Symbol
RELIANCE
TCS
INFY
HDFCBANK
```

### Bhavcopy CSV Structure

The NSE F&O Bhavcopy CSV contains the following key columns (among others):
- INSTRUMENT: Type of instrument (FUTSTK, OPTSTK, etc.)
- SYMBOL: Stock symbol
- EXPIRY_DT: Expiry date
- STRIKE_PR: Strike price (for options)
- OPTION_TYP: Option type (CE for Call, PE for Put)
- OPEN: Opening price
- HIGH: Highest price
- LOW: Lowest price
- CLOSE: Closing price
- SETTLE_PR: Settlement price
- CONTRACTS: Number of contracts
- VAL_INLAKH: Value in lakhs
- OPEN_INT: Open interest
- CHG_IN_OI: Change in open interest

### Output Excel Structure

**Workbook:** bhavcopy_filtered.xlsx

**Sheet 1: "Calls"**
- Contains all rows where OPTION_TYP = 'CE'
- All columns from original Bhavcopy CSV
- Filtered to match uploaded symbols

**Sheet 2: "Puts"**
- Contains all rows where OPTION_TYP = 'PE'
- All columns from original Bhavcopy CSV
- Filtered to match uploaded symbols

### Session Data Model

```python
@dataclass
class ProcessingSession:
    session_id: str
    symbols: List[str]
    status: str  # "uploaded", "processing", "complete", "error"
    created_at: datetime
    result_file: Optional[BytesIO]
    error_message: Optional[str]
    bhavcopy_date: Optional[datetime]
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Valid File Format Acceptance
*For any* file with .txt or .csv extension containing valid content, the system should accept the upload and parse the symbols successfully.
**Validates: Requirements 1.1, 1.2**

### Property 2: Invalid File Format Rejection
*For any* file with an extension other than .txt or .csv, the system should reject the upload and return an error message.
**Validates: Requirements 1.4**

### Property 3: Symbol Normalization
*For any* symbol file containing symbols with mixed case or whitespace, parsing should produce uppercase symbols with whitespace removed.
**Validates: Requirements 8.1, 8.2**

### Property 4: URL Construction Correctness
*For any* valid date, the constructed Bhavcopy URL should follow the format `https://nsearchives.nseindia.com/content/fo/fo[DDMMMYYYY]bhav.csv.zip` where the date is correctly formatted.
**Validates: Requirements 2.1**

### Property 5: Request Headers Presence
*For any* HTTP request to NSE, the request should include User-Agent, Referer, and Accept headers.
**Validates: Requirements 2.2, 7.2**

### Property 6: Retry Logic with Exponential Backoff
*For any* failed HTTP request, the system should retry up to 3 times with delays of at least 1 second, 2 seconds, and 4 seconds respectively.
**Validates: Requirements 2.5, 7.3**

### Property 7: Trading Holiday Fallback
*For any* starting date where the Bhavcopy is unavailable, the system should attempt to fetch from previous calendar days up to 7 days back.
**Validates: Requirements 2.3, 6.1, 6.2**

### Property 8: In-Memory Processing
*For any* Bhavcopy zip file, unzipping and processing should complete without creating any files on disk.
**Validates: Requirements 2.4, 3.1**

### Property 9: Column Preservation
*For any* filtered DataFrame, all columns from the original Bhavcopy CSV should be preserved in the filtered result.
**Validates: Requirements 3.4, 4.6**

### Property 10: Symbol Filtering Correctness
*For any* symbol list and Bhavcopy data, the filtered result should contain only rows where the SYMBOL column matches (case-insensitive) any symbol from the list.
**Validates: Requirements 3.3, 8.3**

### Property 11: Option Type Separation
*For any* filtered Bhavcopy data, rows with OPTION_TYP='CE' should appear only in the Calls sheet, and rows with OPTION_TYP='PE' should appear only in the Puts sheet.
**Validates: Requirements 4.4, 4.5**

### Property 12: Excel Workbook Structure
*For any* generated Excel file, the workbook should contain exactly two worksheets named "Calls" and "Puts".
**Validates: Requirements 4.1, 4.2, 4.3**

### Property 13: Progress Indication
*For any* processing operation, starting the operation should trigger the display of a progress indicator, and completion should hide it.
**Validates: Requirements 5.3**

### Property 14: Error Message Display
*For any* error condition (invalid file, fetch failure, no data found), the system should display a user-friendly error message to the user.
**Validates: Requirements 5.5**

### Property 15: Bhavcopy Date Display
*For any* successfully retrieved Bhavcopy file, the system should display the actual date of the retrieved file to the user.
**Validates: Requirements 6.3**

### Property 17: Date Formatting in Excel
*For any* DataFrame with date columns, the Excel export should contain date strings in DD-MMM-YYYY format without timestamps.
**Validates: Requirements 4.8, 4.9, 9.1, 9.2, 9.3, 9.4**

### Property 18: Processing Console Logs
*For any* processing operation, the system should emit log messages at key stages (fetching, cleaning, generating) that are displayed to the user.
**Validates: Requirements 5.8, 5.9, 5.10, 5.11**
*For any* generated Excel file, the system should include or display a summary showing the count of Call and Put options found.
**Validates: Requirements 8.5**

## Error Handling

### Error Categories

**1. File Upload Errors**
- Invalid file format (not .txt or .csv)
- Empty file
- File too large (implement size limit)
- Malformed content (invalid encoding)

**Error Response:** HTTP 400 Bad Request with descriptive message

**2. NSE Fetch Errors**
- Network connectivity issues
- NSE server unavailable (HTTP 5xx)
- Access denied (HTTP 403)
- File not found (HTTP 404)
- Timeout errors

**Error Response:** HTTP 502 Bad Gateway with user-friendly message indicating NSE unavailability

**3. Data Processing Errors**
- Corrupted zip file
- Missing expected CSV columns
- Encoding issues in CSV
- No matching symbols found

**Error Response:** HTTP 422 Unprocessable Entity with specific error details

**4. Excel Generation Errors**
- Memory exhaustion for very large datasets
- Invalid data types preventing Excel conversion

**Error Response:** HTTP 500 Internal Server Error with generic message

### Error Handling Strategy

**Retry Logic:**
- HTTP requests: 3 retries with exponential backoff (1s, 2s, 4s)
- Trading holiday fallback: Up to 7 days back
- No retries for validation errors (fail fast)

**Logging:**
- Log all HTTP requests and responses (URL, status code, headers)
- Log all errors with stack traces
- Log processing metrics (symbols count, rows filtered, processing time)

**User Communication:**
- Clear, non-technical error messages for end users
- Specific error codes for debugging
- Suggestions for resolution when possible (e.g., "Try again later" for NSE unavailability)

**Graceful Degradation:**
- If no data found for uploaded symbols, return empty Excel with headers
- If partial data available (some symbols match), proceed with available data and warn user

## Testing Strategy

### Dual Testing Approach

The testing strategy employs both unit tests and property-based tests to ensure comprehensive coverage:

**Unit Tests:** Validate specific examples, edge cases, and error conditions
**Property Tests:** Verify universal properties across all inputs

Together, these approaches provide comprehensive coverage where unit tests catch concrete bugs and property tests verify general correctness.

### Property-Based Testing Configuration

**Library:** Hypothesis (Python)

**Configuration:**
- Minimum 100 iterations per property test
- Each test tagged with comment: `# Feature: nse-fo-bhavcopy-processor, Property N: [property text]`
- Use custom strategies for generating:
  - Valid NSE symbol names (uppercase letters, 1-20 characters)
  - Date ranges (past 10 years)
  - CSV data with Bhavcopy structure
  - File content (text and CSV formats)

**Property Test Coverage:**
Each of the 16 correctness properties listed above must be implemented as a property-based test.

### Unit Testing Strategy

**Focus Areas:**
- Specific examples of valid symbol files
- Edge cases: empty files, single symbol, 1000+ symbols
- Date formatting edge cases: month boundaries, year boundaries
- CSV parsing edge cases: special characters, quotes, commas in data
- Error conditions: network failures, malformed responses, corrupted zips
- Integration points: API endpoints, session management

**Test Organization:**
```
tests/
├── unit/
│   ├── test_file_handler.py
│   ├── test_bhavcopy_fetcher.py
│   ├── test_data_processor.py
│   ├── test_excel_generator.py
│   └── test_api_endpoints.py
├── property/
│   ├── test_properties_file_handling.py
│   ├── test_properties_fetching.py
│   ├── test_properties_processing.py
│   └── test_properties_excel.py
└── integration/
    └── test_end_to_end.py
```

### Test Data

**Mock NSE Responses:**
- Sample Bhavcopy CSV files with realistic data
- Various HTTP response codes (200, 404, 403, 500)
- Corrupted zip files for error testing

**Sample Symbol Files:**
- Valid .txt and .csv files
- Files with various encodings
- Edge cases: empty, single symbol, duplicates, whitespace

### Integration Testing

**End-to-End Scenarios:**
1. Upload symbols → Fetch today's Bhavcopy → Generate Excel → Download
2. Upload symbols → Fetch fails (404) → Fallback to previous day → Success
3. Upload symbols → No matching data → Return empty Excel with warning
4. Upload invalid file → Receive error → Upload valid file → Success

**Mocking Strategy:**
- Mock HTTP requests to NSE (use responses library)
- Mock file system operations (verify no disk I/O)
- Mock datetime for testing date-based logic

### Performance Testing

**Benchmarks:**
- Process 100 symbols with 10,000 Bhavcopy rows: < 5 seconds
- Generate Excel with 1,000 rows: < 2 seconds
- Memory usage: < 500MB for typical workload

**Load Testing:**
- Concurrent requests: Support 10 simultaneous users
- Large file handling: Support symbol files up to 10,000 symbols
- Large Bhavcopy: Handle Bhavcopy files up to 50MB

### Manual Testing Checklist

- [ ] UI displays correctly on desktop (Chrome, Firefox, Safari)
- [ ] UI displays correctly on tablet (iPad, Android tablet)
- [ ] Progress bar animates smoothly during processing
- [ ] Download triggers correctly in all browsers
- [ ] Error messages are clear and helpful
- [ ] File upload drag-and-drop works (if implemented)
- [ ] Application works on trading day with live NSE data
- [ ] Application works on weekend/holiday with fallback logic

