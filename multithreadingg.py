import csv
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import List, Optional

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.imdb.com"
MOST_POPULAR_URL = f"{BASE_URL}/chart/moviemeter"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9"
}

@dataclass
class Movie:
    title: str
    date: Optional[str]
    rating: Optional[str]
    synopsis: Optional[str]


def clean_text(text: Optional[str]) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def parse_listing() -> List[str]:
    resp = requests.get(MOST_POPULAR_URL, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    links: List[str] = []
    # Legacy table layout
    for a in soup.select("td.titleColumn a[href^='/title/']"):
        href = a.get("href", "")
        if href.startswith("/title/"):
            links.append(href.split("?")[0])

    # New layout fallback
    if not links:
        for a in soup.select("a.ipc-title-link-wrapper[href^='/title/']"):
            href = a.get("href", "")
            if href.startswith("/title/"):
                links.append(href.split("?")[0])

    # Deduplicate while preserving order
    seen = set()
    result = []
    for href in links:
        if href not in seen:
            seen.add(href)
            result.append(href)
    return result


def parse_detail(href: str) -> Movie:
    url = f"{BASE_URL}{href}"
    resp = requests.get(url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    # Title
    title = None
    title_el = soup.select_one("h1")
    if title_el:
        title = clean_text(title_el.get_text())

    # Year/Date candidates
    date = None
    candidates = [
        "li[data-testid='title-details-releasedate'] a",
        "span.sc-8c396aa2-2.rkqYgY",  # year chip
        "a.ipc-link.ipc-link--baseAlt.ipc-link--inherit-color[href*='releaseinfo']",
    ]
    for sel in candidates:
        el = soup.select_one(sel)
        if el:
            date = clean_text(el.get_text())
            if date:
                break

    # Rating candidates
    rating = None
    rating_candidates = [
        "div[data-testid='hero-rating-bar__aggregate-rating__score'] span",
        "span[itemprop='ratingValue']",
        "span.sc-7ab21ed2-1.jGRxWM",  # numeric rating
    ]
    for sel in rating_candidates:
        el = soup.select_one(sel)
        if el:
            rating_text = clean_text(el.get_text())
            m = re.search(r"\d+(?:\.\d+)?", rating_text)
            rating = m.group(0) if m else rating_text
            if rating:
                break

    # Synopsis candidates
    synopsis = None
    synopsis_candidates = [
        "span[data-testid='plot-l']",
        "span[data-testid='plot']",
        "div[data-testid='storyline']",
        "div.sc-16ede01-0.fMPjMP"  # plot paragraph
    ]
    for sel in synopsis_candidates:
        el = soup.select_one(sel)
        if el:
            synopsis = clean_text(el.get_text())
            if synopsis:
                break

    return Movie(title=title or "", date=date, rating=rating, synopsis=synopsis)


def scrape_multithreaded(max_workers: int = 10) -> List[Movie]:
    hrefs = parse_listing()
    movies: List[Movie] = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_map = {executor.submit(parse_detail, href): href for href in hrefs}
        for future in as_completed(future_map):
            try:
                movie = future.result()
                if movie.title:
                    movies.append(movie)
            except Exception:
                # Skip problematic items quietly
                continue
    return movies


def write_csv(path: str, movies: List[Movie]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Title", "Date", "Rating", "Synopsis"])
        for m in movies:
            writer.writerow([clean_text(m.title), clean_text(m.date), clean_text(m.rating), clean_text(m.synopsis)])


if __name__ == "__main__":
    data = scrape_multithreaded()
    write_csv("movies.csv", data)
    print(f"Saved {len(data)} rows to movies.csv")
