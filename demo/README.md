# Text-to-MQL Demo Documentation

This folder contains all demo-related files for the Text-to-MQL system, reorganized for better project structure.

## 📁 Demo Files

| File | Purpose |
|------|---------|
| `demo.py` | Main demo entry point with guided menu |
| `setup_data.py` | Data setup and management (import/clear/status) |
| `test_queries.py` | Query testing and interactive chat mode |
| `download-data.csv` | FDIC bank failures dataset (574 records) |
| `tools/` | Demo-specific data processing tools |

## 🚀 Quick Start

### 1. Data Setup
```bash
# Import the FDIC bank failures data
python setup_data.py setup

# Check data status
python setup_data.py status

# Clear all data (if needed)
python setup_data.py clear
```

### 2. Test Queries
```bash
# Run all automated tests
python test_queries.py all

# Interactive chat mode
python test_queries.py interactive

# Basic workflow tests
python test_queries.py basic

# Advanced query tests  
python test_queries.py advanced
```

### 3. Guided Demo
```bash
# Run the full guided demo
python demo.py
```

## 📊 Dataset Information

The demo uses real FDIC bank failures data with:
- **574 bank failure records** from 2000-2023
- **Geographic coverage**: All 50 US states + territories
- **Rich metadata**: Bank names, locations, closure dates, acquirers
- **Regional analysis**: Northeast, Southeast, Midwest, Southwest, West

### Sample Queries You Can Try

- "Show me the last 5 bank failures"
- "Find all bank failures in California"
- "Count bank failures by state"
- "Which states have the most bank failures?"
- "Show me bank failures from 2020 onwards"
- "Find banks that failed without an acquirer"

## 🔧 Tools Directory

- `demo_data_generator.py` - Imports and processes FDIC data
- `bank_failures_importer.py` - Alternative data importer
- Both tools support CSV analysis and MongoDB import

## 💡 Tips

1. **First time?** Run `python setup_data.py setup` to import data
2. **Want to experiment?** Use `python test_queries.py interactive`
3. **Need help?** Run any script with `--help` flag
4. **Debugging?** Check the `/logs` folder for detailed logs

## 🔗 Integration

These demo scripts integrate with the main Text-to-MQL system:
- Use the same configuration (`.env` file in project root)
- Connect to the same MongoDB database
- Share the same Redis cache
- Follow the same logging patterns

For production usage, see the main project documentation in `/docs`. 