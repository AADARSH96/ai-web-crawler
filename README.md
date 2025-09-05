# Website Content Filter (Crawl4AI + LLM)

A minimal, ready-to-use project that fetches any public web page and produces clean, LLM-ready Markdown by removing site chrome (nav/headers/footers/ads) while preserving the main content and structure.

## Features
- **Async crawling** via Crawl4AI with a headless browser.
- **LLM-based content filtering** with a **single, domain-agnostic instruction**.
- **Simple CLI**: pass `--url` and `--out` to control input and output.
- **Small footprint**: a single Python file in `src/` plus `requirements.txt`.

## Project Structure
```text
ai-web-crwaler/
├─ src/
│  └─ scrape_and_filter.py      # Main script (well-commented)
├─ .env.example                 # Template for your API key
├─ .gitignore
├─ requirements.txt
└─ README.md
```

## Prerequisites
- Python 3.9+
- OpenAI API key (exported as `OPENAI_API_KEY`)

## Setup
```bash
# 1) Clone or copy this folder
# 2) Create & activate a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3) Install dependencies
pip install -r requirements.txt

# 4) Provide your API key
cp .env.example .env
# Edit .env and set OPENAI_API_KEY, then:
export $(grep -v '^#' .env | xargs)
```

## Usage
```bash
# Run with defaults (Northeastern DS catalog → output.md)
python src/scrape_and_filter.py

# Custom URL and output file
python src/scrape_and_filter.py --url https://example.com/page --out page.md

# Show a visible browser (not headless)
python src/scrape_and_filter.py --no-headless

# Quiet mode
python src/scrape_and_filter.py --quiet
```
