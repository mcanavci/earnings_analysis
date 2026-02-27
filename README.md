# Earnings & Ratio Ratings Generator

Upload KAP/BIST financial statement PDFs, get ratio analysis, visual dashboards, and tweet-ready summaries.

## Quick Start

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 — the frontend proxies `/api` to the backend on port 8000.

## Usage

1. Upload a KAP financial statement PDF
2. Enter the ticker symbol (e.g. TRALT)
3. Optionally enter stock price and shares outstanding for market-based ratios
4. Click "Analiz Et" / "Analyze"
5. View the dashboard, download as PNG, or copy the tweet text
