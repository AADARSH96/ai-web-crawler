#!/usr/bin/env python3
"""
Minimal website-to-Markdown content extractor using Crawl4AI's LLMContentFilter.

WHAT THIS DOES
--------------
- Fetches a web page (default: Northeastern DS course catalog, or a custom --url).
- Runs a domain-agnostic instruction to remove UI noise (nav/headers/footers/ads/etc.).
- Emits clean Markdown of the main content to an output file.

REQUIREMENTS
------------
- Python 3.9+ recommended
- Dependencies from requirements.txt
- An environment variable OPENAI_API_KEY set with your OpenAI API key.
  (You can copy .env.example to .env and fill your key, then `source` it, or use python-dotenv.)

USAGE
-----
python src/scrape_and_filter.py --url https://example.com/some-page --out out.md

Notes:
- By default caching is DISABLED for the crawl to ensure fresh pulls.
- You can tune the instruction block for domain-specific needs.
"""

import os
import argparse
import asyncio
from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from crawl4ai import LLMConfig
from crawl4ai.content_filter_strategy import LLMContentFilter

# -------- Instruction: Generic for ANY website --------
INSTRUCTION = """
You are extracting the MAIN CONTENT from ANY public web page and converting it to clean, LLM-ready Markdown. Keep meaningful structure and wording; remove site chrome and noise.

KEEP (verbatim; minimal edits only to remove UI debris):
- Heading hierarchy (titles, subheadings) → Markdown `#`, `##`, `###`, etc.
- Core body paragraphs that convey information.
- Lists that are part of the content (bulleted/numbered).
- Labeled info lines commonly found across sites, e.g.:
  Prerequisite(s):, Corequisite(s):, Requirement(s):, Attribute(s):,
  Notes:, Warning:, Tip:, Example:, See also:, References:, Related:, Source:
  Render labels in bold: **Notes:** ...
- Essential cross-references, constraints, or disclaimers embedded in content.
- Tables or images ONLY if they have informative captions/alt text; otherwise omit media and leave a short textual placeholder if needed.

EXCLUDE (drop entirely):
- Navigation/header/footer/sidebars, breadcrumbs, cookie banners, popovers, modals.
- Share/print widgets, ads, promos, newsletter/subscribe boxes, login/search UI.
- “Related posts” carousels, tag clouds, pagination controls (“Next”, “Load more”).
- Duplicated fragments caused by responsive/sticky elements.
- Boilerplate legal footers and non-content UI text (e.g., “Back to top”).

OUTPUT FORMAT:
- Valid Markdown only.
- Preserve section order and heading levels as they appear.
- Keep lists using `-` or `1.` as appropriate.
- For labeled info lines, use: **Label:** value
- Do NOT paraphrase, summarize, or invent content. Copy authoritative text as shown.

QUALITY GUIDELINES:
- Prefer the central/primary content region; ignore peripheral UI.
- If the page contains multiple independent entries/items, render each as a `###` subsection titled with its visible name.
- Remove tracking fragments, sticky duplicates, and empty/boilerplate sections.
- If media is essential but lacks usable text, include a concise one-line note instead of embedding.

SAFETY & INTEGRITY:
- Do not fabricate text or structure.
- Do not include personal data unless it is clearly part of the public page content.
"""

async def run(url: str, out_path: str, headless: bool = True, verbose: bool = True) -> None:
    """
    Crawl `url`, filter with LLM instructions, and write Markdown to `out_path`.
    
    Args:
        url: Target web page to fetch.
        out_path: Path to the output Markdown file.
        headless: Run browser in headless mode (default: True).
        verbose: Enable verbose logs (default: True).
    """
    # -- Configure the headless browser runtime for Crawl4AI
    browser_config = BrowserConfig(headless=headless, verbose=verbose)
    
    # -- Disable cache for fresh fetches; switch to ENABLED if you want local caching
    run_config = CrawlerRunConfig(cache_mode=CacheMode.DISABLED)
    
    # -- Ensure OpenAI API key is available
    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("Missing OPENAI_API_KEY environment variable. Export it before running.")
    
    # -- Async context manager starts the browser and orchestrates crawling
    async with AsyncWebCrawler(config=browser_config) as crawler:
        # 1) Fetch the page
        result = await crawler.arun(url, config=run_config)
        html = result.cleaned_html or ""
        if not html.strip():
            raise RuntimeError("Fetched page but 'cleaned_html' is empty. Check the URL or site restrictions.")
        
        # 2) Configure the LLM filter
        llm_cfg = LLMConfig(provider="openai/gpt-4o", api_token=os.getenv("OPENAI_API_KEY"))
        content_filter = LLMContentFilter(
            llm_config=llm_cfg,
            chunk_token_threshold=4096,  # Keep large chunks together for coherent sections
            ignore_cache=True,           # Always call the LLM for filtering; set False to cache
            instruction=INSTRUCTION,
            verbose=verbose
        )
        
        # 3) Apply filtering (returns a list of Markdown chunks)
        filtered_chunks = content_filter.filter_content(html)
        
        # 4) Save as a single Markdown document (join chunks with two newlines)
        os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write("\n\n".join(filtered_chunks))
        
        # 5) Print a small preview & usage stats to stdout
        print(f"[OK] Saved Markdown to: {out_path}")
        print("Preview (first 500 chars):")
        if filtered_chunks:
            print(filtered_chunks[0][:500])
        content_filter.show_usage()

def main():
    parser = argparse.ArgumentParser(description="Website → Markdown extractor using Crawl4AI + LLMContentFilter")
    parser.add_argument("--url", type=str, default="https://catalog.northeastern.edu/course-descriptions/ds/",
                        help="Target page to fetch (default: Northeastern DS catalog).")
    parser.add_argument("--out", type=str, default="output.md",
                        help="Output Markdown path (default: output.md).")
    parser.add_argument("--no-headless", action="store_true",
                        help="Run with a visible browser window (headless=False).")
    parser.add_argument("--quiet", action="store_true",
                        help="Less verbose logs.")
    args = parser.parse_args()
    
    asyncio.run(run(
        url=args.url,
        out_path=args.out,
        headless=not args.no-headless,
        verbose=not args.quiet
    ))

if __name__ == "__main__":
    main()
