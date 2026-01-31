import asyncio
import csv
import re
from dataclasses import dataclass
from typing import List, Optional

import aiohttp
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


async def fetch_text(session: aiohttp.ClientSession, url: str) -> str:
    async with session.get(url, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=30)) as resp:
        resp.raise_for_status()
        return await resp.text()


async def parse_listing(session: aiohttp.ClientSession) -> List[str]:
    html = await fetch_text(session, MOST_POPULAR_URL)
    soup = BeautifulSoup(html, "html.parser")

    links: List[str] = []
    for a in soup.select("td.titleColumn a[href^='/title/']"):
        href = a.get("href", "")
        if href.startswith("/title/"):
            links.append(href.split("?")[0])

    if not links:
        for a in soup.select("a.ipc-title-link-wrapper[href^='/title/']"):
            href = a.get("href", "")
            if href.startswith("/title/"):
                links.append(href.split("?")[0])

    seen = set()
    result = []
    for href in links:
        if href not in seen:
            seen.add(href)
            result.append(href)
    return result


async def parse_detail(session: aiohttp.ClientSession, href: str) -> Optional[Movie]:
    try:
        url = f"{BASE_URL}{href}"
        html = await fetch_text(session, url)
        soup = BeautifulSoup(html, "html.parser")

        title_el = soup.select_one("h1")
        title = clean_text(title_el.get_text()) if title_el else ""

        date = None
        for sel in [
            "li[data-testid='title-details-releasedate'] a",
            "span.sc-8c396aa2-2.rkqYgY",
            "a.ipc-link.ipc-link--baseAlt.ipc-link--inherit-color[href*='releaseinfo']",
        ]:
            el = soup.select_one(sel)
            if el:
                date = clean_text(el.get_text())
                if date:
                    break

        rating = None
        for sel in [
            "div[data-testid='hero-rating-bar__aggregate-rating__score'] span",
            "span[itemprop='ratingValue']",
            "span.sc-7ab21ed2-1.jGRxWM",
        ]:
            el = soup.select_one(sel)
            if el:
                rating_text = clean_text(el.get_text())
                m = re.search(r"\d+(?:\.\d+)?", rating_text)
                rating = m.group(0) if m else rating_text
                if rating:
                    break

        synopsis = None
        for sel in [
            "span[data-testid='plot-l']",
            "span[data-testid='plot']",
            "div[data-testid='storyline']",
            "div.sc-16ede01-0.fMPjMP",
        ]:
            el = soup.select_one(sel)
            if el:
                synopsis = clean_text(el.get_text())
                if synopsis:
                    break

        return Movie(title=title, date=date, rating=rating, synopsis=synopsis)
    except Exception:
        return None


async def scrape_async() -> List[Movie]:
    async with aiohttp.ClientSession() as session:
        hrefs = await parse_listing(session)
        tasks = [parse_detail(session, href) for href in hrefs]
        results = await asyncio.gather(*tasks)
        return [r for r in results if r and r.title]


def write_csv(path: str, movies: List[Movie]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Title", "Date", "Rating", "Synopsis"])
        for m in movies:
            writer.writerow([clean_text(m.title), clean_text(m.date), clean_text(m.rating), clean_text(m.synopsis)])


if __name__ == "__main__":
    data = asyncio.run(scrape_async())
    write_csv("movies_async.csv", data)
    print(f"Saved {len(data)} rows to movies_async.csv")
