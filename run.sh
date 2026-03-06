#!/bin/bash
# Start the Building Code Lookup API
cd "$(dirname "$0")"

# Seed database if it doesn't exist
if [ ! -f data/buildcode.db ]; then
    echo "Seeding database..."
    python3 -m scripts.seed_db
    python3 -m scripts.populate_county_fips
fi

echo "Starting API server on http://localhost:8100"
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8100 --reload
