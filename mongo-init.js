// MongoDB initialization script for Docker deployment
db = db.getSiblingDB('nltomql');

// Create application user
db.createUser({
  user: 'textmql_user',
  pwd: 'user_password',
  roles: [
    {
      role: 'readWrite',
      db: 'nltomql'
    }
  ]
});

// Create indexes for bank_failures collection
db.bank_failures.createIndex({ "state": 1 });
db.bank_failures.createIndex({ "closing_date": 1 });
db.bank_failures.createIndex({ "closure_year": 1 });

print('Database nltomql initialized successfully with user and bank_failures indexes'); 