# NSE F&O Bhavcopy Automation Tool

A professional-grade web application for automating NSE (National Stock Exchange) Futures & Options Bhavcopy data retrieval, filtering, and analysis.

## 🚀 Features

### Core Functionality
- **Automated Bhavcopy Fetching**: Programmatically downloads the latest F&O Bhavcopy from NSE
- **Smart Symbol Filtering**: Upload .txt or .csv files with stock symbols to filter data
- **Multi-File Upload**: Upload multiple symbol files simultaneously
- **Flexible Output Options**:
  - **Combined Excel**: All symbols in one file with separate CALLS and PUTS sheets
  - **Separate Excel Files**: Individual Excel files for each uploaded symbol file (packaged in ZIP)

### Professional Excel Formatting
- ✅ **Bold Dates**: All date columns (EXPIRY_DT, TIMESTAMP) are bold and centered
- ✅ **Centered OHLC**: All OHLC columns (OPEN, HIGH, LOW, CLOSE) are perfectly centered
- ✅ **Clean Date Format**: Dates display as `28-JAN-2026` (no timestamps!)
- ✅ **Centered Numerics**: All numeric columns are automatically centered
- ✅ **Auto-Adjusted Columns**: Column widths automatically fit content

### User Experience
- 🎨 **Modern Dark Theme**: Professional dashboard design
- 📊 **Real-Time Processing Logs**: See exactly what's happening during processing
- 🔄 **Trading Holiday Handling**: Automatically falls back to previous trading days
- 🛡️ **Error Resilience**: Retry logic with exponential backoff for NSE requests
- 📱 **Responsive Design**: Works on desktop and tablet devices

## 📋 Requirements

- Python 3.8+
- pip (Python package manager)

## 🔧 Installation

1. **Clone the repository:**
```bash
git clone https://github.com/yourusername/nse-fo-bhavcopy-tool.git
cd nse-fo-bhavcopy-tool
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Run the application:**
```bash
python run.py
```

4. **Open in browser:**
```
http://localhost:5000
```

## 📖 Usage

### Quick Start

1. **Upload Symbol Files**
   - Click "Choose file(s)..." and select one or more .txt or .csv files
   - Each file should contain NSE stock symbols (one per line)
   - Example format:
     ```
     RELIANCE
     TCS
     INFY
     HDFCBANK
     ```

2. **Choose Output Type**
   - **Combined Excel**: Get all symbols in one Excel file
   - **Separate Excel Files**: Get individual Excel files (one per uploaded file)

3. **Process**
   - Click "Fetch & Process Bhavcopy"
   - Watch real-time processing logs
   - Wait for completion

4. **Download**
   - Click the download button
   - Open Excel file(s) and analyze your data!

### Symbol File Formats

**Text File (.txt):**
```
RELIANCE
TCS
INFY
```

**CSV File (.csv):**
```
Symbol
RELIANCE
TCS
INFY
```

## 🏗️ Project Structure

```
nse-fo-bhavcopy-tool/
├── app/
│   ├── __init__.py
│   ├── main.py                 # Flask application
│   ├── analyzer_routes.py      # Analyzer API routes
│   ├── bhavcopy_analyzer.py    # Bhavcopy processing logic
│   ├── bhavcopy_fetcher.py     # NSE data fetching
│   ├── data_processor.py       # Data filtering and processing
│   ├── excel_generator.py      # Excel file generation
│   └── file_handler.py         # File upload handling
├── templates/
│   ├── analyzer.html           # Main UI (dark theme)
│   └── index.html              # Simple UI (alternative)
├── static/
│   ├── analyzer.js             # Main UI JavaScript
│   ├── script.js               # Simple UI JavaScript
│   └── style.css               # Styling
├── tests/
│   ├── unit/                   # Unit tests
│   └── property/               # Property-based tests
├── requirements.txt            # Python dependencies
├── run.py                      # Application entry point
└── README.md                   # This file
```

## 🔑 Key Features Explained

### Date Formatting Fix
The application ensures all date columns in Excel display cleanly without timestamps:
- **Before**: `27-Jan-2026 00:00:00`
- **After**: `27-Jan-2026` ✅

### Multi-File Upload
Upload multiple symbol files at once:
- Symbols are automatically merged (duplicates removed)
- Choose between combined or separate Excel outputs
- Perfect for managing multiple portfolios

### Trading Holiday Handling
The app automatically handles non-trading days:
- Attempts to fetch current date's Bhavcopy
- Falls back to previous trading days (up to 7 days)
- Displays the actual date of retrieved data

### NSE Request Resilience
Robust handling of NSE server restrictions:
- Chrome User-Agent header to prevent 403 errors
- Retry logic with exponential backoff (3 attempts)
- Detailed logging for debugging

## 🧪 Testing

Run the test suite:
```bash
pytest tests/
```

Run specific tests:
```bash
pytest tests/unit/test_excel_generator.py
pytest tests/unit/test_bhavcopy_fetcher.py
```

## 📊 Excel Output Format

### Combined Output
```
bhavcopy_filtered_20260128.xlsx
├── CALLS Sheet
│   └── All Call options (CE) for all symbols
└── PUTS Sheet
    └── All Put options (PE) for all symbols
```

### Separate Output
```
bhavcopy_filtered_20260128.zip
├── symbols_file1_bhavcopy_20260128.xlsx
│   ├── CALLS Sheet
│   └── PUTS Sheet
└── symbols_file2_bhavcopy_20260128.xlsx
    ├── CALLS Sheet
    └── PUTS Sheet
```

## 🛠️ Configuration

### Server Configuration
Edit `app/main.py` to configure:
- Port number (default: 5000)
- Debug mode
- CORS settings
- Session timeout

### Logging
Logs are written to `app.log` with the following levels:
- INFO: General application flow
- WARNING: Potential issues
- ERROR: Errors that need attention

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- NSE (National Stock Exchange of India) for providing Bhavcopy data
- Flask framework for the web application
- openpyxl for Excel file generation
- pandas for data processing

## 📧 Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Contact: your.email@example.com

## 🔄 Version History

### v1.0.0 (2026-01-28)
- Initial release
- Multi-file upload support
- Combined and separate Excel output options
- Professional Excel formatting (bold dates, centered OHLC)
- Clean date format without timestamps
- Dark-themed UI with real-time processing logs
- Trading holiday handling
- NSE request resilience

---

**Made with ❤️ for NSE F&O traders**
