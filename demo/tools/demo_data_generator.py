"""Bank failures data importer for text-to-MQL functionality."""

import csv
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', 'src'))

from src.core.logger import get_logger, log_performance
from src.core.exceptions import DataImportError, DatabaseConnectionError, handle_exceptions

logger = get_logger(__name__)


class DemoDataGenerator:
    """Imports FDIC bank failures data from CSV into MongoDB."""
    
    def __init__(self, database: Optional[Database] = None):
        """Initialize with database connection."""
        self.db = database
        logger.info(f"Initialized DemoDataGenerator with database: {database.name if database is not None else 'None'}")
        
    @handle_exceptions
    @log_performance("Load bank failures from CSV")
    def load_bank_failures_from_csv(self, csv_file_path: str = None) -> List[Dict[str, Any]]:
        """Load bank failures data from CSV file.
        
        Args:
            csv_file_path: Path to the bank failures CSV file
            
        Returns:
            List of bank failure documents
        """
        
        # Default to the CSV file in the demo directory
        if csv_file_path is None:
            csv_file_path = os.path.join(os.path.dirname(__file__), '..', 'download-data.csv')
        
        if not os.path.exists(csv_file_path):
            logger.error(f"CSV file not found: {csv_file_path}")
            raise DataImportError(f"CSV file not found: {csv_file_path}")
        
        logger.info(f"Loading bank failures from: {csv_file_path}")
        
        bank_failures = []
        
        try:
            # Use latin-1 encoding (confirmed working from our test)
            with open(csv_file_path, 'r', encoding='latin-1') as csvfile:
                reader = csv.DictReader(csvfile)
                
                for row_idx, row in enumerate(reader, 1):
                    try:
                        # Clean up the column names (remove special characters)
                        cleaned_row = {}
                        for key, value in row.items():
                            clean_key = key.replace('\xa0', '').strip()
                            cleaned_row[clean_key] = value.strip() if value else None
                        
                        # Parse closing date
                        closing_date = None
                        if cleaned_row.get('Closing Date'):
                            try:
                                closing_date = datetime.strptime(cleaned_row['Closing Date'], '%d-%b-%y')
                            except ValueError:
                                try:
                                    closing_date = datetime.strptime(cleaned_row['Closing Date'], '%d-%b-%Y')
                                except ValueError:
                                    logger.warning(f"Could not parse date '{cleaned_row['Closing Date']}' for row {row_idx}")
                        
                        # Parse certificate number and fund number
                        cert_num = None
                        fund_num = None
                        
                        try:
                            cert_num = int(cleaned_row['Cert']) if cleaned_row.get('Cert') else None
                        except (ValueError, TypeError):
                            pass
                            
                        try:
                            fund_num = int(cleaned_row['Fund']) if cleaned_row.get('Fund') else None
                        except (ValueError, TypeError):
                            pass
                        
                        # Create bank failure document
                        bank_failure = {
                            "bank_name": cleaned_row.get('Bank Name'),
                            "city": cleaned_row.get('City'),
                            "state": cleaned_row.get('State'),
                            "certificate_number": cert_num,
                            "acquiring_institution": cleaned_row.get('Acquiring Institution'),
                            "closing_date": closing_date,
                            "fund_number": fund_num,
                            "closure_year": closing_date.year if closing_date else None,
                            "closure_month": closing_date.month if closing_date else None,
                            "had_acquirer": cleaned_row.get('Acquiring Institution') != 'No Acquirer',
                            "state_region": self._get_state_region(cleaned_row.get('State')),
                            "data_source": "FDIC Bank Failures",
                            "import_timestamp": datetime.now()
                        }
                        
                        bank_failures.append(bank_failure)
                        
                    except Exception as e:
                        logger.warning(f"Error processing row {row_idx}: {e}")
                        continue
                        
        except Exception as e:
            logger.error(f"Error reading CSV file: {e}")
            raise DataImportError(f"Error reading CSV file: {e}")
        
        if bank_failures:
            if self.db is not None:
                try:
                    # Clear existing data and insert new
                    self.db.bank_failures.delete_many({})
                    result = self.db.bank_failures.insert_many(bank_failures)
                    logger.info(f"✅ Imported {len(result.inserted_ids)} bank failures into 'bank_failures' collection")
                except PyMongoError as e:
                    logger.error(f"Failed to insert bank failures: {e}")
                    raise DataImportError(f"Failed to insert bank failures: {e}")
            else:
                logger.info(f"✅ Processed {len(bank_failures)} bank failure records from CSV")
        else:
            logger.warning("No valid bank failure records found in CSV")
            
        return bank_failures
    
    def _get_state_region(self, state: str) -> str:
        """Map state abbreviation to US region."""
        if not state:
            return "Unknown"
            
        regions = {
            # Northeast
            'CT': 'Northeast', 'ME': 'Northeast', 'MA': 'Northeast', 'NH': 'Northeast',
            'NJ': 'Northeast', 'NY': 'Northeast', 'PA': 'Northeast', 'RI': 'Northeast', 'VT': 'Northeast',
            
            # Southeast
            'AL': 'Southeast', 'AR': 'Southeast', 'FL': 'Southeast', 'GA': 'Southeast',
            'KY': 'Southeast', 'LA': 'Southeast', 'MS': 'Southeast', 'NC': 'Southeast',
            'SC': 'Southeast', 'TN': 'Southeast', 'VA': 'Southeast', 'WV': 'Southeast',
            
            # Midwest
            'IL': 'Midwest', 'IN': 'Midwest', 'IA': 'Midwest', 'KS': 'Midwest',
            'MI': 'Midwest', 'MN': 'Midwest', 'MO': 'Midwest', 'NE': 'Midwest',
            'ND': 'Midwest', 'OH': 'Midwest', 'SD': 'Midwest', 'WI': 'Midwest',
            
            # Southwest
            'AZ': 'Southwest', 'NM': 'Southwest', 'OK': 'Southwest', 'TX': 'Southwest',
            
            # West
            'AK': 'West', 'CA': 'West', 'CO': 'West', 'HI': 'West', 'ID': 'West',
            'MT': 'West', 'NV': 'West', 'OR': 'West', 'UT': 'West', 'WA': 'West', 'WY': 'West',
            
            # Other
            'DC': 'Northeast', 'PR': 'Territory', 'VI': 'Territory', 'GU': 'Territory'
        }
        
        return regions.get(state, 'Unknown')

    @handle_exceptions
    def generate_all_demo_data(self) -> None:
        """Generate demo data by importing bank failures from CSV."""
        logger.info("🚀 Importing bank failures data...")
        
        try:
            self.load_bank_failures_from_csv()
            logger.info("✅ Demo data import complete!")
        except Exception as e:
            logger.error(f"Demo data import failed: {e}")
            raise

    @handle_exceptions
    def get_collections_summary(self) -> Dict[str, Any]:
        """Get summary of all collections in the database."""
        if self.db is None:
            logger.error("No database connection available for summary")
            raise DataImportError("No database connection available")
            
        logger.info("Generating collections summary...")
        
        try:
            collections = self.db.list_collection_names()
            summary = {
                "database_name": self.db.name,
                "total_collections": len(collections),
                "collections": {}
            }
            
            for col_name in collections:
                try:
                    count = self.db[col_name].count_documents({})
                    # Get a sample document to show structure
                    sample = self.db[col_name].find_one()
                    summary["collections"][col_name] = {
                        "document_count": count,
                        "sample_fields": list(sample.keys()) if sample else []
                    }
                    logger.debug(f"Collection {col_name}: {count} documents")
                except Exception as e:
                    logger.warning(f"Error getting summary for collection {col_name}: {e}")
                    summary["collections"][col_name] = {"error": str(e)}
            
            logger.info(f"Summary generated for {len(collections)} collections")
            return summary
            
        except PyMongoError as e:
            logger.error(f"Database error generating summary: {e}")
            raise DatabaseConnectionError(f"Failed to generate summary: {e}")
        except Exception as e:
            logger.error(f"Unexpected error generating summary: {e}")
            raise DataImportError(f"Failed to generate summary: {e}")

    @handle_exceptions
    @log_performance("Analyze CSV data")
    def analyze_csv_data(self, csv_file_path: str = None) -> Dict[str, Any]:
        """Analyze the CSV data without importing to MongoDB.
        
        Args:
            csv_file_path: Path to the bank failures CSV file
            
        Returns:
            Dictionary containing analysis results
        """
        # Default to the CSV file in the demo directory
        if csv_file_path is None:
            csv_file_path = os.path.join(os.path.dirname(__file__), '..', 'download-data.csv')
            
        # Save current DB connection and temporarily set to None to avoid MongoDB operations
        original_db = self.db
        self.db = None
        
        try:
            bank_failures = self.load_bank_failures_from_csv(csv_file_path)
        finally:
            # Restore original DB connection
            self.db = original_db
        
        if not bank_failures:
            return {"error": "No bank failure data found"}
        
        # Analyze the data
        years = [bf['closure_year'] for bf in bank_failures if bf['closure_year']]
        states = [bf['state'] for bf in bank_failures if bf['state']]
        regions = [bf['state_region'] for bf in bank_failures if bf['state_region']]
        acquirers = [bf['acquiring_institution'] for bf in bank_failures if bf['acquiring_institution'] and bf['had_acquirer']]
        
        analysis = {
            "total_records": len(bank_failures),
            "year_range": {
                "earliest": min(years) if years else None,
                "latest": max(years) if years else None
            },
            "geographic_coverage": {
                "states_count": len(set(states)),
                "regions_count": len(set(regions)),
                "top_states": self._get_top_items(states, 5),
                "regions_distribution": self._get_top_items(regions)
            },
            "recent_failures": {
                "2020_onwards": sum(1 for y in years if y >= 2020),
                "2010_onwards": sum(1 for y in years if y >= 2010),
                "2000_onwards": sum(1 for y in years if y >= 2000)
            },
            "acquirer_stats": {
                "with_acquirer": sum(1 for bf in bank_failures if bf['had_acquirer']),
                "no_acquirer": sum(1 for bf in bank_failures if not bf['had_acquirer']),
                "top_acquirers": self._get_top_items(acquirers, 5)
            },
            "data_quality": {
                "complete_records": sum(1 for bf in bank_failures if all([
                    bf['bank_name'], bf['city'], bf['state'], bf['closing_date']
                ])),
                "missing_dates": sum(1 for bf in bank_failures if not bf['closing_date']),
                "missing_locations": sum(1 for bf in bank_failures if not bf['city'] or not bf['state'])
            }
        }
        
        return analysis
    
    def _get_top_items(self, items: List[str], top_n: int = None) -> Dict[str, int]:
        """Get top N most frequent items from a list."""
        from collections import Counter
        counter = Counter(items)
        if top_n:
            return dict(counter.most_common(top_n))
        return dict(counter)


def test_csv_only():
    """Test CSV loading without MongoDB."""
    print("🧪 Testing CSV loading only...")
    generator = DemoDataGenerator()  # No database connection
    
    try:
        analysis = generator.analyze_csv_data()
        
        if "error" not in analysis:
            print(f"\n📊 CSV Analysis Results:")
            print(f"   Total records: {analysis['total_records']}")
            print(f"   Year range: {analysis['year_range']['earliest']} - {analysis['year_range']['latest']}")
            print(f"   States covered: {analysis['geographic_coverage']['states_count']}")
            print(f"   Recent failures (2020+): {analysis['recent_failures']['2020_onwards']}")
            print(f"   Records with acquirer: {analysis['acquirer_stats']['with_acquirer']}")
            print(f"   Complete records: {analysis['data_quality']['complete_records']}")
            
            print(f"\n🏆 Top 5 States by Failures:")
            for state, count in analysis['geographic_coverage']['top_states'].items():
                print(f"     {state}: {count}")
            
            print(f"\n🌎 Regional Distribution:")
            for region, count in analysis['geographic_coverage']['regions_distribution'].items():
                print(f"     {region}: {count}")
            
            return True
        else:
            print(f"❌ CSV analysis failed: {analysis['error']}")
            return False
            
    except Exception as e:
        print(f"❌ CSV test failed: {e}")
        return False


def main():
    """Main function to import bank failures data."""
    import sys
    from ..core.config import config
    
    # Check for test mode
    if len(sys.argv) > 1 and sys.argv[1] == "--test-csv":
        return test_csv_only()
    
    # Normal mode with MongoDB
    try:
        # Connect to MongoDB
        client = MongoClient(config.MONGODB_URI)
        db = client[config.DATABASE_NAME]
        
        generator = DemoDataGenerator(db)
        
        print("📈 Loading FDIC bank failures data...")
        generator.load_bank_failures_from_csv()
        
        # Print summary
        summary = generator.get_collections_summary()
        print(f"\n📋 Database Summary:")
        print(f"Database: {summary['database_name']}")
        print(f"Collections: {summary['total_collections']}")
        
        for col_name, info in summary["collections"].items():
            if "error" not in info:
                print(f"  - {col_name}: {info['document_count']} documents")
                if col_name == "bank_failures":
                    print(f"    📈 Real FDIC bank failure data from CSV")
                print(f"    Fields: {', '.join(info['sample_fields'][:6])}{'...' if len(info['sample_fields']) > 6 else ''}")
            else:
                print(f"  - {col_name}: Error - {info['error']}")
        
        # Show data analysis
        analysis = generator.analyze_csv_data()
        if "error" not in analysis:
            print(f"\n📊 Data Analysis:")
            print(f"  Year range: {analysis['year_range']['earliest']} - {analysis['year_range']['latest']}")
            print(f"  Geographic coverage: {analysis['geographic_coverage']['states_count']} states")
            print(f"  Recent failures (2020+): {analysis['recent_failures']['2020_onwards']}")
        
        client.close()
        
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")
        print("🧪 Running CSV test instead...")
        return test_csv_only()
    
    print(f"\n📋 Usage:")
    print(f"  python demo_data_generator.py              # Import bank failures to MongoDB")
    print(f"  python demo_data_generator.py --test-csv   # Test CSV reading only")


if __name__ == "__main__":
    main() 