# Data Import Documentation

This document explains how the text-to-MQL system imports and processes real-world data for demonstration and testing purposes.

## 📊 Overview

The system uses **real FDIC bank failure data** from the `download-data.csv` file to create a meaningful dataset for text-to-MQL queries. This approach provides realistic data that users can explore with natural language queries.

## 🏗️ Data Import Architecture

```mermaid
graph TD
    A[📄 download-data.csv] --> B[🔍 DemoDataGenerator]
    B --> C[📊 CSV Parser]
    C --> D[🧮 Data Processor]
    D --> E[🗄️ MongoDB]
    D --> F[📈 Analysis Engine]
    
    C --> C1[🧹 Column Cleaning<br/>📅 Date Parsing<br/>🔢 Type Conversion]
    D --> D1[🏛️ Bank Data Structure<br/>🌎 Regional Mapping<br/>📝 Data Enrichment]
    E --> E1[🗂️ bank_failures Collection<br/>💾 Document Storage]
    F --> F1[📊 Statistics<br/>🎯 Top States<br/>🌍 Regional Distribution]
    
    style A fill:#e3f2fd
    style B fill:#f3e5f5
    style C fill:#e8f5e8
    style D fill:#fff3e0
    style E fill:#fce4ec
    style F fill:#e0f2f1
```

## 📂 Data Source

### FDIC Bank Failures Dataset
- **Source**: `download-data.csv` - Real FDIC bank failure data
- **Records**: 572 bank failures from 2000-2025
- **Coverage**: 44 US states across all regions
- **Format**: CSV with special character encoding (latin-1)

### Raw Data Structure
```csv
Bank Name,City,State,Cert,Acquiring Institution,Closing Date,Fund
The Santa Anna National Bank,Santa Anna,TX,5520,Coleman County State Bank,27-Jun-25,10549
Pulaski Savings Bank,Chicago,IL,28611,Millennium Bank,17-Jan-25,10548
...
```

## 🔄 Import Process

### 1. CSV Parsing (`load_bank_failures_from_csv`)
- **Encoding Handling**: Uses `latin-1` to handle special characters
- **Column Cleaning**: Removes non-printable characters (`\xa0`)
- **Error Recovery**: Skips malformed rows with logging

### 2. Data Processing & Enrichment
- **Date Parsing**: Handles multiple date formats (`%d-%b-%y`, `%d-%b-%Y`)
- **Type Conversion**: Converts certificate and fund numbers to integers
- **Regional Mapping**: Maps state abbreviations to US regions
- **Data Validation**: Identifies acquirer status and data completeness

### 3. Document Structure
Each bank failure is stored as a MongoDB document:

```javascript
{
  "bank_name": "First National Bank",
  "city": "Anytown",
  "state": "CA",
  "certificate_number": 12345,
  "acquiring_institution": "Acquiring Bank",
  "closing_date": ISODate("2023-01-15"),
  "fund_number": 10001,
  "closure_year": 2023,
  "closure_month": 1,
  "had_acquirer": true,
  "state_region": "West",
  "data_source": "FDIC Bank Failures",
  "import_timestamp": ISODate("2025-01-01T12:00:00Z")
}
```

## 📈 Data Analysis

### Geographic Distribution
- **Top 5 States by Failures**: GA (93), FL (76), IL (70), CA (43), MN (23)
- **Regional Breakdown**:
  - Southeast: 220 failures (38.5%)
  - Midwest: 166 failures (29.0%)
  - West: 102 failures (17.8%)
  - Southwest: 41 failures (7.2%)
  - Northeast: 29 failures (5.1%)
  - Territory: 4 failures (0.7%)

### Temporal Distribution
- **Timeline**: 2000-2025
- **Recent Activity**: 13 failures since 2020
- **Peak Period**: 2008-2012 financial crisis

### Acquisition Analysis
- **With Acquirer**: 541 banks (94.6%)
- **No Acquirer**: 31 banks (5.4%)
- **Data Quality**: 100% complete records

## 🛠️ Usage

### Command Line Interface

```bash
# Import bank failures to MongoDB
python -m src.tools.demo_data_generator

# Test CSV parsing without MongoDB
python -m src.tools.demo_data_generator --test-csv

# Import only bank failures (legacy compatibility)
python -m src.tools.demo_data_generator --bank-failures-only
```

### Programmatic Usage

```python
from src.tools.demo_data_generator import DemoDataGenerator
from pymongo import MongoClient

# Initialize with database connection
client = MongoClient("mongodb://localhost:27017")
db = client["texttomql"]
generator = DemoDataGenerator(db)

# Import data
generator.load_bank_failures_from_csv()

# Analyze without importing
analysis = generator.analyze_csv_data()
print(f"Total records: {analysis['total_records']}")
```

## 🔧 Technical Implementation

### Class: `DemoDataGenerator`

#### Key Methods
- `load_bank_failures_from_csv()` - Main import function
- `analyze_csv_data()` - Data analysis without MongoDB
- `get_collections_summary()` - Database summary
- `_get_state_region()` - Geographic mapping utility

#### Error Handling
- **File Not Found**: Graceful error with clear message
- **Encoding Issues**: Automatic handling with latin-1
- **Date Parsing**: Multiple format attempts with warnings
- **MongoDB Errors**: Transaction rollback and detailed logging

#### Performance Features
- **Logging Integration**: Detailed operation tracking
- **Performance Monitoring**: Timing decorators for key operations
- **Memory Efficiency**: Streaming CSV processing
- **Batch Operations**: Bulk MongoDB inserts

## 🎯 Text-to-MQL Query Examples

Once imported, users can query the bank failure data with natural language:

### Discovery Queries
- "What collections are available?"
- "Show me the structure of the bank_failures collection"

### Simple Queries
- "Find all bank failures in Texas"
- "Show me banks that failed in 2023"
- "List banks with no acquirer"

### Analytical Queries
- "Count bank failures by state"
- "What's the average number of failures per year?"
- "Show me the most recent bank failures"

### Complex Queries
- "Find banks that failed in the Southeast region during 2008-2012"
- "Show me California banks that failed but had no acquirer"
- "List the top 5 acquiring institutions by number of acquisitions"

## 🔍 Data Quality Metrics

- **Completeness**: 100% of records have required fields
- **Accuracy**: All dates successfully parsed and validated
- **Consistency**: Standardized state codes and regional mapping
- **Timeliness**: Data includes recent failures through 2025
- **Relevance**: Real regulatory data suitable for financial analysis

## 🚀 Future Enhancements

- **Additional Datasets**: FDIC institution data, financial metrics
- **Real-time Updates**: Automated fetching of latest FDIC data  
- **Data Validation**: Enhanced schema validation and constraints
- **Performance Optimization**: Indexing strategies and query optimization
- **API Integration**: Direct FDIC API consumption for live data

## 📝 Logging and Monitoring

The import process includes comprehensive logging:

```
2025-07-01 23:08:02,294 - INFO - Loading bank failures from: download-data.csv
2025-07-01 23:08:02,314 - INFO - ✅ Imported 572 bank failures into 'bank_failures' collection
2025-07-01 23:08:02,315 - INFO - Load bank failures from CSV completed in 0.02s
```

All operations are tracked with timing information and error details for debugging and performance analysis. 