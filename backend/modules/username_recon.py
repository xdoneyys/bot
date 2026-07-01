"""
Modul SOCMINT - username enumeration.
Pendekatan ringan ala WhatsMyName: cek langsung ke endpoint profil tiap platform,
tanpa perlu API key. Bisa nambah entri di SITES kapan aja.
"""
import asyncio
import httpx

# name, url_template, status yang menandakan "user ditemukan"
SITES = [
    {"name": "GitHub", "url": "https://github.com/{u}", "found_if": 200},
    {"name": "Instagram", "url": "https://www.instagram.com/{u}/", "found_if": 200},
    {"name": "Twitter/X", "url": "https://x.com/{u}", "found_if": 200},
    {"name": "TikTok", "url": "https://www.tiktok.com/@{u}", "found_if": 200},
    {"name": "Telegram", "url": "https://t.me/{u}", "found_if": 200},
    {"name": "Reddit", "url": "https://www.reddit.com/user/{u}/about.json", "found_if": 200},
    {"name": "Facebook", "url": "https://www.facebook.com/{u}", "found_if": 200},
    {"name": "YouTube", "url": "https://www.youtube.com/@{u}", "found_if": 200},
    {"name": "Pinterest", "url": "https://www.pinterest.com/{u}/", "found_if": 200},
    {"name": "Steam", "url": "https://steamcommunity.com/id/{u}", "found_if": 200},
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}


async def _check_site(client: httpx.AsyncClient, site: dict, username: str) -> dict:
    url = site["url"].format(u=username)
    try:
        resp = await client.get(url, headers=HEADERS, timeout=10, follow_redirects=True)
        found = resp.status_code == site["found_if"]
        return {"platform": site["name"], "url": url, "found": found}
    except Exception:
        return {"platform": site["name"], "url": url, "found": False, "error": "timeout/unreachable"}


async def run(username: str) -> dict:
    async with httpx.AsyncClient() as client:
        tasks = [_check_site(client, site, username) for site in SITES]
        results = await asyncio.gather(*tasks)

    found_platforms = [r for r in results if r.get("found")]
    return {
        "query": username,
        "type": "username",
        "found_count": len(found_platforms),
        "results": results,
    }
