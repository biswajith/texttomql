"""Demo data generator for testing text-to-MQL functionality."""

import random
import csv
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from .logger import get_logger, log_performance
from .exceptions import DataImportError, DatabaseConnectionError, handle_exceptions

logger = get_logger(__name__)


class DemoDataGenerator:
    """Generates realistic demo data for testing."""
    
    def __init__(self, database: Optional[Database] = None):
        """Initialize with database connection."""
        self.db = database
        logger.info(f"Initialized DemoDataGenerator with database: {database.name if database else 'None'}")
        
    @handle_exceptions
    @log_performance("Generate users collection")
    def generate_users_collection(self, count: int = 100) -> None:
        """Generate a users collection with realistic data."""
        logger.info(f"Generating {count} users...")
        
        first_names = [
            "John", "Jane", "Michael", "Sarah", "David", "Emily", "Robert", "Jessica",
            "William", "Ashley", "James", "Amanda", "Christopher", "Melissa", "Daniel",
            "Jennifer", "Matthew", "Lisa", "Anthony", "Michelle", "Mark", "Kimberly"
        ]
        
        last_names = [
            "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
            "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
            "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Thompson"
        ]
        
        departments = ["Engineering", "Sales", "Marketing", "HR", "Finance", "Operations"]
        
        users = []
        for i in range(count):
            created_date = datetime.now() - timedelta(days=random.randint(1, 1095))
            
            user = {
                "user_id": f"USR{i+1:04d}",
                "first_name": random.choice(first_names),
                "last_name": random.choice(last_names),
                "email": f"user{i+1}@company.com",
                "age": random.randint(22, 65),
                "department": random.choice(departments),
                "salary": random.randint(40000, 200000),
                "hire_date": created_date,
                "active": random.choice([True, True, True, False]),
                "performance_rating": round(random.uniform(2.5, 5.0), 1)
            }
            users.append(user)
        
        # Clear existing data and insert new
        if not self.db:
            raise DataImportError("Database connection is required")
        
        try:
            self.db.users.delete_many({})
            result = self.db.users.insert_many(users)
            logger.info(f"✅ Generated {len(result.inserted_ids)} users in 'users' collection")
        except PyMongoError as e:
            logger.error(f"Failed to insert users: {e}")
            raise DataImportError(f"Failed to insert users: {e}")
    
    @handle_exceptions
    @log_performance("Generate orders collection")
    def generate_orders_collection(self, count: int = 500) -> None:
        """Generate an orders collection with realistic e-commerce data."""
        logger.info(f"Generating {count} orders...")
        
        products = [
            {"name": "Laptop", "category": "Electronics", "price": 999.99},
            {"name": "Smartphone", "category": "Electronics", "price": 699.99},
            {"name": "Headphones", "category": "Electronics", "price": 199.99},
            {"name": "Tablet", "category": "Electronics", "price": 399.99},
            {"name": "Coffee Maker", "category": "Appliances", "price": 89.99},
            {"name": "Microwave", "category": "Appliances", "price": 129.99},
            {"name": "Blender", "category": "Appliances", "price": 79.99},
            {"name": "T-Shirt", "category": "Clothing", "price": 24.99},
            {"name": "Jeans", "category": "Clothing", "price": 59.99},
            {"name": "Sneakers", "category": "Clothing", "price": 119.99},
            {"name": "Book", "category": "Books", "price": 14.99},
            {"name": "Notebook", "category": "Office", "price": 9.99}
        ]
        
        statuses = ["pending", "processing", "shipped", "delivered", "cancelled"]
        payment_methods = ["credit_card", "debit_card", "paypal", "bank_transfer"]
        
        orders = []
        for i in range(count):
            order_date = datetime.now() - timedelta(days=random.randint(1, 365))
            
            # Generate order items
            num_items = random.randint(1, 5)
            order_items = []
            total_amount = 0
            
            for _ in range(num_items):
                product = random.choice(products)
                quantity = random.randint(1, 3)
                item_total = product["price"] * quantity
                total_amount += item_total
                
                order_items.append({
                    "product_name": product["name"],
                    "category": product["category"],
                    "price": product["price"],
                    "quantity": quantity,
                    "item_total": round(item_total, 2)
                })
            
            order = {
                "order_id": f"ORD{i+1:06d}",
                "customer_id": f"CUST{random.randint(1, 200):04d}",
                "order_date": order_date,
                "status": random.choice(statuses),
                "payment_method": random.choice(payment_methods),
                "items": order_items,
                "subtotal": round(total_amount, 2),
                "tax": round(total_amount * 0.08, 2),
                "shipping": round(random.uniform(5.99, 15.99), 2),
                "total_amount": round(total_amount * 1.08 + random.uniform(5.99, 15.99), 2),
                "shipping_address": {
                    "street": f"{random.randint(100, 9999)} Main St",
                    "city": random.choice(["New York", "Los Angeles", "Chicago", "Houston"]),
                    "state": random.choice(["NY", "CA", "IL", "TX"]),
                    "zip_code": f"{random.randint(10000, 99999)}"
                },
                "tracking_number": f"TRK{random.randint(100000000, 999999999)}" if random.random() > 0.3 else None
            }
            orders.append(order)
        
        # Clear existing data and insert new
        if not self.db:
            raise DataImportError("Database connection is required")
        
        try:
            self.db.orders.delete_many({})
            result = self.db.orders.insert_many(orders)
            logger.info(f"✅ Generated {len(result.inserted_ids)} orders in 'orders' collection")
        except PyMongoError as e:
            logger.error(f"Failed to insert orders: {e}")
            raise DataImportError(f"Failed to insert orders: {e}")
    
    @handle_exceptions
    @log_performance("Generate products collection")
    def generate_products_collection(self, count: int = 50) -> None:
        """Generate a products collection."""
        logger.info(f"Generating {count} products...")
        
        categories = ["Electronics", "Appliances", "Clothing", "Books", "Office", "Sports", "Home"]
        brands = ["TechCorp", "HomeBrand", "StyleCo", "BookHouse", "OfficeMax", "SportsPro", "HomeStyle"]
        
        products = []
        for i in range(count):
            category = random.choice(categories)
            created_date = datetime.now() - timedelta(days=random.randint(30, 730))
            
            product = {
                "product_id": f"PROD{i+1:04d}",
                "name": f"Product {i+1}",
                "description": f"High-quality {category.lower()} product with advanced features",
                "category": category,
                "brand": random.choice(brands),
                "price": round(random.uniform(9.99, 999.99), 2),
                "cost": round(random.uniform(5.99, 499.99), 2),
                "stock_quantity": random.randint(0, 1000),
                "weight": round(random.uniform(0.1, 10.0), 2),
                "dimensions": {
                    "length": round(random.uniform(1.0, 50.0), 1),
                    "width": round(random.uniform(1.0, 30.0), 1),
                    "height": round(random.uniform(1.0, 20.0), 1)
                },
                "rating": round(random.uniform(3.0, 5.0), 1),
                "reviews_count": random.randint(0, 500),
                "tags": random.sample([
                    "bestseller", "new", "sale", "featured", "premium", "eco-friendly", 
                    "wireless", "portable", "durable", "lightweight"
                ], k=random.randint(1, 4)),
                "created_date": created_date,
                "last_updated": created_date + timedelta(days=random.randint(0, 100)),
                "active": random.choice([True, True, True, False])  # 75% active
            }
            products.append(product)
        
        # Clear existing data and insert new
        if not self.db:
            raise DataImportError("Database connection is required")
        
        try:
            self.db.products.delete_many({})
            result = self.db.products.insert_many(products)
            logger.info(f"✅ Generated {len(result.inserted_ids)} products in 'products' collection")
        except PyMongoError as e:
            logger.error(f"Failed to insert products: {e}")
            raise DataImportError(f"Failed to insert products: {e}")
    
    @handle_exceptions
    @log_performance("Generate events collection")
    def generate_events_collection(self, count: int = 200) -> None:
        """Generate an events/logs collection."""
        logger.info(f"Generating {count} events...")
        
        event_types = ["login", "logout", "purchase", "view_product", "add_to_cart", 
                      "remove_from_cart", "search", "error", "signup", "password_reset"]
        
        events = []
        for i in range(count):
            event_time = datetime.now() - timedelta(
                days=random.randint(0, 30),
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59)
            )
            
            event = {
                "event_id": f"EVT{i+1:06d}",
                "timestamp": event_time,
                "event_type": random.choice(event_types),
                "user_id": f"USR{random.randint(1, 100):04d}",
                "session_id": f"SESS{random.randint(100000, 999999)}",
                "ip_address": f"{random.randint(1, 255)}.{random.randint(1, 255)}.{random.randint(1, 255)}.{random.randint(1, 255)}",
                "user_agent": random.choice([
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"
                ]),
                "metadata": {
                    "page_url": f"/page{random.randint(1, 20)}",
                    "referrer": random.choice([None, "google.com", "facebook.com", "direct"]),
                    "duration_seconds": random.randint(1, 300) if random.random() > 0.5 else None
                }
            }
            events.append(event)
        
        # Clear existing data and insert new
        if not self.db:
            raise DataImportError("Database connection is required")
        
        try:
            self.db.events.delete_many({})
            result = self.db.events.insert_many(events)
            logger.info(f"✅ Generated {len(result.inserted_ids)} events in 'events' collection")
        except PyMongoError as e:
            logger.error(f"Failed to insert events: {e}")
            raise DataImportError(f"Failed to insert events: {e}")
    
    @handle_exceptions
    @log_performance("Load bank failures from CSV")
    def load_bank_failures_from_csv(self, csv_file_path: str = "download-data.csv") -> List[Dict[str, Any]]:
        """Load bank failures data from CSV file.
        
        Args:
            csv_file_path: Path to the bank failures CSV file
            
        Returns:
            List of bank failure documents
        """
        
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
            if self.db:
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
    @log_performance("Generate all demo data")
    def generate_all_demo_data(self) -> None:
        """Generate all demo collections including bank failures."""
        logger.info("🚀 Generating all demo data...")
        
        try:
            self.generate_users_collection(100)
            self.generate_orders_collection(500)
            self.generate_products_collection(50)
            self.generate_events_collection(200)
            self.load_bank_failures_from_csv()
            logger.info("✅ Demo data generation complete!")
        except Exception as e:
            logger.error(f"Demo data generation failed: {e}")
            raise

    @handle_exceptions
    def get_collections_summary(self) -> Dict[str, Any]:
        """Get summary of all collections in the database."""
        if not self.db:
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


def test_csv_only():
    """Test CSV loading without MongoDB."""
    print("🧪 Testing CSV loading only...")
    generator = DemoDataGenerator()  # No database connection
    
    bank_failures = generator.load_bank_failures_from_csv()
    
    if bank_failures:
        print(f"\n📊 CSV Test Results:")
        print(f"   Total records: {len(bank_failures)}")
        print(f"   Sample record: {bank_failures[0]}")
        
        # Quick stats
        years = [bf['closure_year'] for bf in bank_failures if bf['closure_year']]
        states = [bf['state'] for bf in bank_failures if bf['state']]
        
        print(f"   Year range: {min(years)} - {max(years)}")
        print(f"   States covered: {len(set(states))}")
        print(f"   Recent failures (2020+): {sum(1 for y in years if y >= 2020)}")
        
        return True
    else:
        print("❌ CSV test failed!")
        return False


def main():
    """Main function to generate demo data."""
    import sys
    from config import config
    
    # Check for test mode
    if len(sys.argv) > 1 and sys.argv[1] == "--test-csv":
        return test_csv_only()
    
    # Normal mode with MongoDB
    try:
        # Connect to MongoDB
        client = MongoClient(config.MONGODB_URI)
        db = client[config.DATABASE_NAME]
        
        generator = DemoDataGenerator(db)
        
        # Check if user wants to load only bank failures
        if len(sys.argv) > 1 and sys.argv[1] == "--bank-failures-only":
            print("📈 Loading bank failures data only...")
            generator.load_bank_failures_from_csv()
        else:
            # Generate all demo data
            generator.generate_all_demo_data()
        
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
        
        client.close()
        
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")
        print("🧪 Running CSV test instead...")
        return test_csv_only()
    
    print(f"\n📋 Usage:")
    print(f"  python demo_data_generator.py                    # Generate all data")
    print(f"  python demo_data_generator.py --bank-failures-only  # Load only bank failures")
    print(f"  python demo_data_generator.py --test-csv            # Test CSV reading only")


if __name__ == "__main__":
    main() 