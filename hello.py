"""
extract_article_info.py
------------------------
Reads the contents of five web pages (Wikipedia articles) related to
technology, sports, education and healthcare, then uses regular
expressions to extract:

    * dates          (e.g. 12/05/2024, 5 June 2023, January 3, 2025)
    * email IDs      (e.g. someone@example.com)
    * web URLs       (e.g. https://example.com/page)
    * hashtags       (e.g. #Technology)  -- if any are present
    * numbers        (e.g. 42, 1,000, 3.14)
    * years          (e.g. 2025)

All extracted information is written to a single CSV file
("extracted_info.csv") with appropriate headings.

Only the Python standard library is used, so no extra packages are
required to run this script.
"""

import csv
import html
import re
import urllib.request
from urllib.error import URLError, HTTPError

# ---------------------------------------------------------------------------
# 1. The five pages to read (topic + URL).
# ---------------------------------------------------------------------------
ARTICLES = [
    ("Technology", "https://en.wikipedia.org/wiki/Artificial_intelligence"),
    ("Technology", "https://en.wikipedia.org/wiki/Machine_learning"),
    ("Sports",     "https://en.wikipedia.org/wiki/Association_football"),
    ("Education",  "https://en.wikipedia.org/wiki/Education"),
    ("Healthcare", "https://en.wikipedia.org/wiki/Health_care"),
]

# ---------------------------------------------------------------------------
# 2. Regular expressions for each type of information.
# ---------------------------------------------------------------------------
MONTHS = (
    r"(?:January|February|March|April|May|June|July|August|"
    r"September|October|November|December)"
)

PATTERNS = {
    # Dates: numeric (12/05/2024, 12-05-2024) OR with month names
    #        (5 June 2023  /  January 3, 2025).
    "Date": re.compile(
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"                 # 12/05/2024
        r"|\b\d{1,2}\s+" + MONTHS + r"\s+\d{4}\b"            # 5 June 2023
        r"|\b" + MONTHS + r"\s+\d{1,2},?\s+\d{4}\b"          # January 3, 2025
    ),
    # Email addresses.
    "Email": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    # Web URLs.
    "URL": re.compile(r"https?://[^\s\"'<>)\]}]+"),
    # Hashtags.
    "Hashtag": re.compile(r"#\w+"),
    # Years such as 2025 (1000-2099).
    "Year": re.compile(r"\b(?:1\d{3}|20\d{2})\b"),
    # Numbers: integers or decimals, optional thousands separators.
    "Number": re.compile(r"\b\d{1,3}(?:,\d{3})+(?:\.\d+)?\b|\b\d+(?:\.\d+)?\b"),
}


# Keep the CSV small: save at most this many items of each type, per page.
MAX_PER_TYPE = 10


# ---------------------------------------------------------------------------
# 3. Helper: download a page and return its visible text.
# ---------------------------------------------------------------------------
def fetch_text(url):
    """Download the URL and return plain, tag-free text."""
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; InfoExtractor/1.0)"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = response.read().decode("utf-8", errors="ignore")

    # Remove <script> and <style> blocks completely.
    raw = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", raw)
    # Remove all remaining HTML tags.
    text = re.sub(r"(?s)<[^>]+>", " ", raw)
    # Turn HTML entities (&amp;, &nbsp;, ...) into normal characters.
    text = html.unescape(text)
    # Collapse whitespace.
    text = re.sub(r"\s+", " ", text)
    return text


# ---------------------------------------------------------------------------
# 4. Helper: extract unique matches (order preserved) for one pattern.
# ---------------------------------------------------------------------------
def extract_unique(pattern, text):
    seen = set()
    ordered = []
    for match in pattern.findall(text):
        if match not in seen:
            seen.add(match)
            ordered.append(match)
    return ordered


# ---------------------------------------------------------------------------
# 5. Main: read pages, extract info, write one CSV file.
# ---------------------------------------------------------------------------
def main():
    output_file = "extracted_info.csv"

    # Build the header: for every information type we store a count column
    # and an "examples" column, giving one tidy row per article.
    header = ["Category", "Source URL"]
    for info_type in PATTERNS:
        header.append(f"{info_type} (count)")
        header.append(f"{info_type} (examples)")

    with open(output_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)

        for category, url in ARTICLES:
            print(f"Reading [{category}] {url} ...")
            try:
                text = fetch_text(url)
            except (URLError, HTTPError, TimeoutError) as err:
                print(f"  !! Could not read the page: {err}")
                row = [category, url] + ["ERROR", str(err)] + [""] * (len(header) - 4)
                writer.writerow(row)
                continue

            row = [category, url]
            for info_type, pattern in PATTERNS.items():
                values = extract_unique(pattern, text)
                # Full count of unique matches, but only a few examples shown.
                examples = "; ".join(values[:MAX_PER_TYPE])
                row.append(len(values))
                row.append(examples)
                print(f"    {info_type:8s}: {len(values)} found")
            writer.writerow(row)
            print()

    print(f"Done. Summary of extracted information saved to '{output_file}'.")


if __name__ == "__main__":
    main()