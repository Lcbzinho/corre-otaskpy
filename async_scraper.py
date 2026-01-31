import asyncio
import csv
from typing import List, Tuple

import aiohttp
from bs4 import BeautifulSoup

URL = "https://quotes.toscrape.com/"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
}


async def fetch(session: aiohttp.ClientSession, url: str) -> str:
    async with session.get(url, headers=HEADERS, timeout=aiohttp.ClientTimeout(total=20)) as resp:
        resp.raise_for_status()
        return await resp.text()


def parse_quotes(html: str) -> List[Tuple[str, str, str]]:
    soup = BeautifulSoup(html, "html.parser")
    rows: List[Tuple[str, str, str]] = []
    for q in soup.select("div.quote"):
        text = q.select_one("span.text")
        author = q.select_one("small.author")
        tags = ",".join([t.get_text(strip=True) for t in q.select("div.tags a.tag")])
        rows.append((text.get_text(strip=True) if text else "", author.get_text(strip=True) if author else "", tags))
    return rows


async def main() -> None:
    async with aiohttp.ClientSession() as session:
        html = await fetch(session, URL)
        rows = parse_quotes(html)
        with open("resultados.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Quote", "Author", "Tags"])
            writer.writerows(rows)
        print(f"Saved {len(rows)} rows to resultados.csv")


if __name__ == "__main__":
    asyncio.run(main())
