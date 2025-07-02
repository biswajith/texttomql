
// Create indexes for bank_failures collection
db.bank_failures.createIndex({ "state": 1 });
db.bank_failures.createIndex({ "closing_date": 1 });
db.bank_failures.createIndex({ "closure_year": 1 });

print('Database nltomql initialized successfully with user and bank_failures indexes'); 