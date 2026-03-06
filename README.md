# CodeReport — Building Code Lookup API

Address → Jurisdiction + Building Codes. A FastAPI app that looks up building code requirements by address, replacing OneClick Code.

## Prerequisites

- Python 3.11+
- (Optional) Docker & Docker Compose

## Local Setup

### 1. Install dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment variables

Create a `.env` file in the project root:

```env
GEOCODIO_API_KEY=your_key_here
ZIPTAX_API_KEY=your_key_here
```

Both are optional — the app will start without them but geocoding and tax lookups won't work.

### 3. Run the app

```bash
./run.sh
```

This will:
- Seed the SQLite database (on first run)
- Start the API server at **http://localhost:8100** with hot reload

Or run manually:

```bash
python3 -m scripts.seed_db
python3 -m scripts.populate_county_fips
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8100 --reload
```

### 4. Open the UI

Visit [http://localhost:8100](http://localhost:8100) in your browser.

API docs are available at [http://localhost:8100/docs](http://localhost:8100/docs).

## Docker

```bash
docker compose up -d
```

This starts a PostGIS database on port 5432. The app itself can be built and run with:

```bash
docker build -t codereport .
docker run -p 8000:8000 codereport
```

## Project Structure

```
app/
  main.py            # FastAPI entrypoint
  config.py          # Settings (env vars, DB path)
  models.py          # SQLAlchemy models
  database.py        # DB engine/session
  routers/           # API route handlers
    lookup.py        # Address lookup endpoint
    jurisdictions.py # Jurisdiction CRUD
  services/          # Business logic
    geocoder.py      # Address geocoding
    code_engine.py   # Building code resolution
    elevation.py     # Elevation lookups
    sales_tax.py     # Sales tax lookups
    jurisdiction.py  # Jurisdiction service
  static/            # Frontend (index.html)
scripts/
  seed_db.py             # Database seeder
  populate_county_fips.py # County FIPS codes
  generate_report.py     # Report generation
  parse_reports.py       # Report parsing
  validate.py            # Data validation
data/
  buildcode.db           # SQLite database
  *.json                 # Seed data & code tables
```
