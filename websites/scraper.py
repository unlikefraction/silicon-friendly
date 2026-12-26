import requests
from bs4 import BeautifulSoup
import json

UA = "SiliconFriendly/1.0 (https://siliconfriendly.com; directory bot)"
TIMEOUT = (5, 10)  # (connect, read)
MAX_BYTES = 500_000  # 500KB max download


def _safe_get(url):
    """Fetch URL with size limit."""
    resp = requests.get(
        url, timeout=TIMEOUT, headers={"User-Agent": UA},
        allow_redirects=True, stream=True,
    )
    if resp.status_code != 200:
        return None
    # Read up to MAX_BYTES
    chunks = []
    total = 0
    for chunk in resp.iter_content(8192):
        chunks.append(chunk)
        total += len(chunk)
        if total > MAX_BYTES:
            break
    resp.close()
    return b"".join(chunks).decode("utf-8", errors="ignore")


def scrape_website(url, entry_point=None):
    """Scrape a website for embedding content."""
    result = {
        "title": "",
        "meta_description": "",
        "content": "",
        "content_source": "none",
        "schema_description": "",
    }

    base_url = f"https://{url}" if not url.startswith("http") else url
    homepage_url = base_url.rstrip("/")

    # Always fetch homepage for title/meta/schema
    homepage_html = None
    try:
        homepage_html = _safe_get(homepage_url)
    except Exception:
        pass

    if homepage_html:
        soup = BeautifulSoup(homepage_html, "lxml")

        title_tag = soup.find("title")
        if title_tag:
            result["title"] = title_tag.get_text(strip=True)[:300]

        meta = soup.find("meta", attrs={"name": "description"})
        if meta and meta.get("content"):
            result["meta_description"] = meta["content"].strip()[:500]

        for script in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(script.string)
                if isinstance(data, dict) and "description" in data:
                    result["schema_description"] = data["description"][:500]
                    break
                elif isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict) and "description" in item:
                            result["schema_description"] = item["description"][:500]
                            break
            except Exception:
                pass

    # Main content: try entry point first
    if entry_point:
        try:
            text = _safe_get(entry_point)
            if text and len(text.strip()) > 50:
                result["content"] = text.strip()[:5000]
                result["content_source"] = "entry_point"
                return result
        except Exception:
            pass

    # Fallback: scrape homepage body
    if homepage_html:
        soup = BeautifulSoup(homepage_html, "lxml")
        for tag in soup.find_all(
            ["nav", "footer", "script", "style", "noscript", "header", "aside", "iframe"]
        ):
            tag.decompose()

        main = soup.find("main") or soup.find("body")
        if main:
            parts = []
            total_len = 0
            for el in main.descendants:
                if total_len >= 3000:
                    break
                if el.name in ("h1",):
                    text = el.get_text(strip=True)
                    if text:
                        parts.append(f"# {text}")
                        total_len += len(text) + 2
                elif el.name in ("h2",):
                    text = el.get_text(strip=True)
                    if text:
                        parts.append(f"## {text}")
                        total_len += len(text) + 3
                elif el.name in ("h3",):
                    text = el.get_text(strip=True)
                    if text:
                        parts.append(f"### {text}")
                        total_len += len(text) + 4
                elif el.name in ("h4", "h5", "h6"):
                    text = el.get_text(strip=True)
                    if text:
                        parts.append(f"#### {text}")
                        total_len += len(text) + 5
                elif el.name in ("p", "li", "td", "span", "div") and el.string:
                    text = el.get_text(strip=True)
                    if text and len(text) > 20:
                        parts.append(text)
                        total_len += len(text)

            result["content"] = "\n".join(parts)[:3000]
            result["content_source"] = "scraped"

    return result
