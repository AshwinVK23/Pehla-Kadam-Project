# job-feed-starter

A small Python and static-web fresher job feed that cleans `data/jobs.json` (325 fictional posts), normalizes city aliases, deduplicates listings, and serves a fresher-only feed sorted newest first.

## Running Tests

```bash
pytest -q
```

Or with `uv`:

```bash
uv run --with pytest pytest -q
```

## Running the Backend HTTP API

Start the built-in zero-dependency HTTP server on `http://127.0.0.1:8000`:

```bash
python -m jobfeed.api
```

### Example API Requests

```bash
# List all fresher jobs (newest first)
curl "http://127.0.0.1:8000/jobs"

# Filter by city and role substring (case-insensitive)
curl "http://127.0.0.1:8000/jobs?city=Pune&q=analyst"

# URL-encoded role query
curl "http://127.0.0.1:8000/jobs?q=data%20analyst"
```

Example `200 OK` JSON response (`GET /jobs?city=Pune&q=analyst`):

```json
{
  "count": 1,
  "jobs": [
    {
      "id": "J150",
      "title": "Data Analyst",
      "company": "Nova Tech",
      "city": "Pune",
      "experience": "0-2 yrs",
      "posted_on": "2026-11-13",
      "url": "https://jobs.example.com/150"
    }
  ]
}
```

## Running the Frontend Locally

Serve the repository root with any static HTTP server so `index.html` can fetch `./data/jobs.json`:

```bash
python -m http.server 3000
```

Then open `http://localhost:3000`.

## Static Deployment

Deploy the repository root (publishing both `index.html` and `data/jobs.json`) to GitHub Pages, Netlify, or Vercel (e.g., `npx vercel --prod`).
