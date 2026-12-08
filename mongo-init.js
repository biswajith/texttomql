// Runs once, on the first start of an empty MongoDB data volume.
// The docker-entrypoint-initdb.d mechanism executes this in the database named by
// MONGO_INITDB_DATABASE (DATABASE_NAME in .env, default text_to_mql_db).
db.bank_failures.createIndex({ "state": 1 });
db.bank_failures.createIndex({ "closing_date": 1 });
db.bank_failures.createIndex({ "closure_year": 1 });

print('Created bank_failures indexes in database ' + db.getName());
