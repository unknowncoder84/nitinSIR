# Requirements Document: NSE F&O Bhavcopy Processor

## Introduction

The NSE F&O Bhavcopy Processor is a web application that automates the retrieval and filtering of NSE (National Stock Exchange) Futures & Options Bhavcopy data. Users upload a list of stock symbols, and the system fetches the latest daily F&O Bhavcopy from NSE, filters it to match the uploaded symbols, and generates a downloadable Excel file with separate tabs for Call and Put options.

## Glossary

- **NSE**: National Stock Exchange of India
- **F&O**: Futures and Options trading segment
- **Bhavcopy**: Daily report of all trades executed on the exchange
- **Symbol**: Stock ticker symbol (e.g., RELIANCE, TCS, INFY)
- **CE**: Call Option (European style)
- **PE**: Put Option (European style)
- **Strike_Price**: The predetermined price at which an option can be exercised
- **System**: The NSE F&O Bhavcopy Processor web application
- **User**: Person interacting with the web application
- **Symbol_File**: Text or CSV file containing NSE stock symbols
- **Bhavcopy_Archive**: Zip file containing the daily F&O Bhavcopy CSV
- **Filtered_Data**: CSV data containing only rows matching uploaded symbols
- **Output_File**: Excel file with separate tabs for Calls and Puts

## Requirements

### Requirement 1: File Upload

**User Story:** As a user, I want to upload a file containing stock symbols, so that I can filter the Bhavcopy data for only the stocks I'm interested in.

#### Acceptance Criteria

1. THE System SHALL accept file uploads in .txt format
2. THE System SHALL accept file uploads in .csv format
3. WHEN a user uploads a file, THE System SHALL validate that the file contains valid NSE stock symbols
4. WHEN a user uploads an invalid file format, THE System SHALL reject the upload and display an error message
5. WHEN a user uploads an empty file, THE System SHALL reject the upload and display an error message

### Requirement 2: Bhavcopy Retrieval

**User Story:** As a user, I want the system to automatically fetch the latest F&O Bhavcopy from NSE, so that I don't have to manually download it.

#### Acceptance Criteria

1. WHEN a user clicks the fetch button, THE System SHALL construct the Bhavcopy URL using the current date in DDMMMYYYY format
2. WHEN making HTTP requests to NSE, THE System SHALL include a Chrome User-Agent header
3. WHEN the current date's Bhavcopy is unavailable, THE System SHALL attempt to fetch the previous trading day's file
4. WHEN a Bhavcopy file is successfully retrieved, THE System SHALL download the zip file to memory
5. IF the NSE server returns an error response, THEN THE System SHALL retry the request up to 3 times with exponential backoff
6. IF all retry attempts fail, THEN THE System SHALL display an error message to the user

### Requirement 3: Data Processing

**User Story:** As a user, I want the system to extract and filter the Bhavcopy data, so that I only see data for my selected symbols.

#### Acceptance Criteria

1. WHEN a Bhavcopy_Archive is downloaded, THE System SHALL unzip the file in memory without writing to disk
2. WHEN the CSV file is extracted, THE System SHALL parse it using appropriate encoding
3. WHEN filtering data, THE System SHALL match rows where the symbol column matches any symbol from the Symbol_File
4. WHEN filtering data, THE System SHALL preserve all columns from the original CSV
5. WHEN processing rows, THE System SHALL identify the Option_Type field containing CE or PE values
6. WHEN processing rows, THE System SHALL identify the Strike_Price field containing numeric strike prices

### Requirement 4: Excel Generation

**User Story:** As a user, I want to download an Excel file with separate tabs for Calls and Puts, so that I can easily analyze the options data.

#### Acceptance Criteria

1. WHEN generating the Output_File, THE System SHALL create an Excel workbook with two worksheets
2. THE System SHALL name the first worksheet "Calls"
3. THE System SHALL name the second worksheet "Puts"
4. WHEN populating the Calls worksheet, THE System SHALL include only rows where Option_Type equals CE
5. WHEN populating the Puts worksheet, THE System SHALL include only rows where Option_Type equals PE
6. WHEN writing data to worksheets, THE System SHALL preserve column headers from the original CSV
7. WHEN the Output_File is generated, THE System SHALL make it available for download
8. WHEN processing date columns, THE System SHALL convert all date fields to clean string format (DD-MMM-YYYY)
9. THE System SHALL ensure Excel cells containing dates do NOT display timestamps (00:00:00)
10. THE System SHALL apply date formatting to columns including EXPIRY_DT, TIMESTAMP, and any other date fields

### Requirement 5: User Interface

**User Story:** As a user, I want a clean and modern interface with visual feedback, so that I know the system is processing my request.

#### Acceptance Criteria

1. THE System SHALL display a file upload component with clear instructions
2. THE System SHALL display a button to trigger Bhavcopy fetching and processing
3. WHEN processing begins, THE System SHALL display a progress indicator
4. WHEN processing is complete, THE System SHALL display a download button for the Output_File
5. WHEN an error occurs, THE System SHALL display a user-friendly error message
6. THE System SHALL use a responsive design that works on desktop and tablet devices
7. THE System SHALL implement a dark-themed professional dashboard design
8. THE System SHALL display a "Processing Console" showing real-time operation logs
9. WHEN fetching data, THE System SHALL display log messages like "Fetching from NSE..."
10. WHEN cleaning data, THE System SHALL display log messages like "Cleaning Timestamps..."
11. WHEN generating Excel, THE System SHALL display log messages like "Generating Excel..."

### Requirement 6: Trading Holiday Handling

**User Story:** As a user, I want the system to handle trading holidays gracefully, so that I can still get the most recent data even on non-trading days.

#### Acceptance Criteria

1. WHEN the current date's Bhavcopy is not available, THE System SHALL attempt to fetch the file from the previous calendar day
2. THE System SHALL continue attempting previous days up to 7 days back
3. WHEN a valid Bhavcopy file is found, THE System SHALL display the date of the retrieved file to the user
4. IF no Bhavcopy file is found within 7 days, THEN THE System SHALL display an error message indicating no recent data is available

### Requirement 7: Request Resilience

**User Story:** As a system administrator, I want the application to handle NSE server restrictions, so that requests are not blocked or rejected.

#### Acceptance Criteria

1. WHEN making HTTP requests, THE System SHALL include a User-Agent header mimicking Chrome browser
2. WHEN making HTTP requests, THE System SHALL include appropriate Referer and Accept headers
3. THE System SHALL implement a minimum delay of 1 second between retry attempts
4. THE System SHALL log all HTTP request attempts and responses for debugging

### Requirement 8: Data Validation

**User Story:** As a user, I want the system to validate data integrity, so that I can trust the filtered results.

#### Acceptance Criteria

1. WHEN parsing the Symbol_File, THE System SHALL remove whitespace from symbol names
2. WHEN parsing the Symbol_File, THE System SHALL convert symbols to uppercase
3. WHEN filtering Bhavcopy data, THE System SHALL perform case-insensitive symbol matching
4. WHEN no matching symbols are found, THE System SHALL display a warning message
5. WHEN the Output_File is generated, THE System SHALL include a summary showing the count of Call and Put options found

### Requirement 9: Date Formatting

**User Story:** As a user, I want date columns in the Excel output to display cleanly without timestamps, so that the data is professional and easy to read.

#### Acceptance Criteria

1. WHEN processing Bhavcopy data, THE System SHALL identify all date columns (EXPIRY_DT, TIMESTAMP, etc.)
2. WHEN converting dates for Excel export, THE System SHALL use pd.to_datetime() followed by .dt.strftime('%d-%b-%Y')
3. THE System SHALL ensure final Excel cells contain only date strings (e.g., "28-JAN-2026")
4. THE System SHALL NOT allow timestamps (00:00:00) to appear in Excel date cells
5. WHEN date conversion fails for any cell, THE System SHALL preserve the original value and log a warning
