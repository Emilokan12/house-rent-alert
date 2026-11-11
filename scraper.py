from os import link
import re
from urllib.parse import urljoin
from pydantic import ValidationError
from model import PropertyIn, save_property
import time
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://propertypro.ng"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0 Safari/537.36"
}

def fetch_page(url: str) -> BeautifulSoup | None:
    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        print(url, "->", response.status_code)
        response.raise_for_status()
    except requests.RequestException as e:
        print("Request failed:", e)
        return None
    time.sleep(2)
    return BeautifulSoup(response.text, "html.parser")


def clean_price(text: str | None) -> float | None:
    if not text:
        return None
    digits = re.sub(r"[^\d]", "", text.split("/")[0])  # "₦ 25,000,000/year" -> "25000000"
    return float(digits) if digits else None


def get_text(card, selector: str) -> str | None:
    el = card.select_one(selector)
    return el.get_text(" ", strip=True) if el else None

def get_location(card, title: str | None) -> str | None:
    if not title:
        return None
    strings = list(card.stripped_strings)
    if title in strings:
        i = strings.index(title)
        if i + 1 < len(strings):
            return strings[i + 1]
    return None


def parse_card(card) -> PropertyIn | None:
    link = card.select_one("a[href]")
    if not link:
        return None
    text = card.get_text(" ", strip=True)
    beds = re.search(r"(\d+)\s*Beds?", text)
    title = get_text(card, "h2, h3, h4")
    try:
        return PropertyIn(
            url=urljoin(BASE_URL, link["href"]),
            title=title,
            price=clean_price(get_text(card, ".pl-price")),
            location=get_location(card, title),
            bedrooms=int(beds.group(1)) if beds else None,
            source="propertypro",
        )
    except ValidationError as e:
        print("Skipped bad card:", e)
        return None


def scrape_page(url: str) -> list[PropertyIn]:
    soup = fetch_page(url)
    if not soup:
        return []
    listings = [parse_card(c) for c in soup.select("div.property-listing")]
    return [l for l in listings if l]

def scrape_pages(base_url: str, pages: int = 3) -> list[PropertyIn]:
    results = []
    for page in range(1, pages + 1):
        url = base_url if page == 1 else f"{base_url}?page={page}"   # adjust to the real pattern
        results.extend(scrape_page(url))
    return results


if __name__ == "__main__":
    url = "https://propertypro.ng/property-for-rent/flat-apartment"
    listings = scrape_page(url)
    new = [l for l in listings if save_property(l)]
    print(f"Scraped {len(listings)}, saved {len(new)} new")