# Quick Start Guide - NSE Bhavcopy Analyzer

## 🚀 Getting Started

### 1. Access the Analyzer
Open your browser and navigate to:
```
http://localhost:5000/analyzer
```

### 2. Upload Your Bhavcopy File
- Click the upload area or drag & drop your file
- Supported formats: `.csv` or `.zip`
- Works with NSE F&O and Equity bhavcopy files

### 3. Select Columns
- **Mandatory columns** (locked): Date, Open, High, Low, Close
- **Optional columns**: Choose at least 1 additional column
- Common selections: Symbol, Strike Price, Option Type, Volume, Open Interest

### 4. Preview & Sort
- Select a column to sort by (optional)
- Choose ascending or descending order
- Click "Fetch Data" to see preview
- First 100 rows shown, total count displayed

### 5. Export to Excel
- Click "Download Excel (.xlsx)"
- File saved as: `NSE_Bhavcopy_Filtered_YYYYMMDD.xlsx`
- Contains exactly what you previewed

---

## 📊 Sample Test File

Use the included `test_bhavcopy_sample.csv` to test the analyzer:
- Contains 10 rows of F&O options data
- Includes RELIANCE, TCS, INFY, HDFC
- Both CE (Call) and PE (Put) options

---

## ✅ What Makes This Special

### Intelligent Parsing
- **Auto-detects** delimiter (comma or pipe)
- **Auto-detects** header row
- **Handles Indian number formatting**: `1,19,21,32,650.00` ✓
- **Fuzzy column matching**: Works with different column name variations
- **Handles null values**: `-` treated as null

### No Hardcoded Assumptions
- Adapts to your bhavcopy structure
- Won't reject valid NSE files
- Supports custom formats

### Real Data Processing
- No mock data
- No fake success messages
- Fails loudly with clear error messages
- Shows exactly what will be exported

---

## 🔧 Troubleshooting

### "Invalid bhavcopy file"
- Check file format (must be CSV or ZIP containing CSV)
- Ensure file has headers
- Verify file is not corrupted

### "Please select at least one additional column"
- You must select at least 1 optional column
- Mandatory columns are always included automatically

### "No data available for selected columns"
- All rows may have null values in selected columns
- Try selecting different columns

### "Invalid session"
- Session may have expired
- Upload your file again to start fresh

---

## 📝 Column Mapping Reference

The analyzer recognizes these column name variations:

| Internal Name | Recognized Variations |
|--------------|----------------------|
| symbol | SYMBOL, STOCK, UNDERLYING, TICKER |
| trade_date | TIMESTAMP, DATE, TRADE_DATE, DT |
| expiry_date | EXPIRY_DT, EXPIRY, EXP_DATE |
| option_type | OPTION_TYP, OPT_TYPE, CE/PE |
| strike_price | STRIKE_PR, STRIKE, STK_PRICE |
| open | OPEN, OPEN_PRICE |
| high | HIGH, HIGH_PRICE |
| low | LOW, LOW_PRICE |
| close | CLOSE, CLOSE_PRICE |
| volume | CONTRACTS, VOL, TRADED_QTY |
| open_interest | OPEN_INT, OI, OPENINT |
| change_oi | CHG_IN_OI, OI_CHANGE |

---

## 🎯 Pro Tips

1. **Sort by Strike Price** to see options in order
2. **Sort by Volume** to find most traded contracts
3. **Sort by OI Change** to identify unusual activity
4. **Include Symbol + Strike + Option Type** for complete option identification
5. **Export immediately** after preview - sessions may expire

---

## 🌐 Server Info

**URL**: http://localhost:5000/analyzer
**Status**: ✅ Running
**Auto-reload**: Enabled (changes detected automatically)

---

## 📞 Need Help?

Check the detailed documentation in:
- `ANALYZER_COMPLETION_SUMMARY.md` - Full technical details
- `ANALYZER_README.md` - Original feature documentation

---

**Happy Analyzing! 📈**
