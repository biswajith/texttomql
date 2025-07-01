"""Demo data generator for testing text-to-MQL functionality."""

import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
from pymongo import MongoClient
from pymongo.database import Database


class DemoDataGenerator:
    """Generates realistic demo data for testing."""
    
    def __init__(self, database: Database):
        """Initialize with database connection."""
        self.db = database
        
    def generate_users_collection(self, count: int = 100) -> None:
        """Generate a users collection with realistic data."""
        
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
        self.db.users.delete_many({})
        self.db.users.insert_many(users)
        print(f"Generated {count} users in 'users' collection")
    
    def generate_orders_collection(self, count: int = 500) -> None:
        """Generate an orders collection with realistic e-commerce data."""
        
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
        self.db.orders.delete_many({})
        self.db.orders.insert_many(orders)
        print(f"Generated {count} orders in 'orders' collection")
    
    def generate_products_collection(self, count: int = 50) -> None:
        """Generate a products collection."""
        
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
        self.db.products.delete_many({})
        self.db.products.insert_many(products)
        print(f"Generated {count} products in 'products' collection")
    
    def generate_events_collection(self, count: int = 200) -> None:
        """Generate an events/logs collection."""
        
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
        self.db.events.delete_many({})
        self.db.events.insert_many(events)
        print(f"Generated {count} events in 'events' collection")
    
    def generate_all_demo_data(self) -> None:
        """Generate all demo collections."""
        print("Generating demo data...")
        self.generate_users_collection(100)
        self.generate_orders_collection(500)
        self.generate_products_collection(50)
        self.generate_events_collection(200)
        print("Demo data generation complete!")
    
    def get_collections_summary(self) -> Dict[str, Any]:
        """Get summary of all collections in the database."""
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
            except Exception as e:
                summary["collections"][col_name] = {"error": str(e)}
        
        return summary


def main():
    """Main function to generate demo data."""
    from config import config
    
    # Connect to MongoDB
    client = MongoClient(config.MONGODB_URI)
    db = client[config.DATABASE_NAME]
    
    # Generate demo data
    generator = DemoDataGenerator(db)
    generator.generate_all_demo_data()
    
    # Print summary
    summary = generator.get_collections_summary()
    print("\nDatabase Summary:")
    print(f"Database: {summary['database_name']}")
    print(f"Collections: {summary['total_collections']}")
    
    for col_name, info in summary["collections"].items():
        if "error" not in info:
            print(f"  - {col_name}: {info['document_count']} documents")
            print(f"    Fields: {', '.join(info['sample_fields'][:5])}{'...' if len(info['sample_fields']) > 5 else ''}")
        else:
            print(f"  - {col_name}: Error - {info['error']}")
    
    client.close()


if __name__ == "__main__":
    main() 