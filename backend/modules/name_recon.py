"""
Modul recon berdasarkan NAMA.
MVP ini pakai pendekatan dork-query generator + (opsional) SerpApi kalau ada API key.
Tanpa API key, kita generate link dork siap-klik biar tetap actionable buat user.

Catatan penting: pencarian nama itu ambigu (banyak orang nama sama), jadi hasilnya
lebih ke arah "kandidat & pointer pencarian", bukan kepastian identitas tunggal.
"""
import os
import urllib.parse
import httpx

SERPAPI_KEY = os.getenv("SERPAPI_KEY")  # opsional, isi di .env kalau mau hasil auto-fetch


def build_dork_queries(name: str) -> dict:
    q = urllib.parse.quote(f'"{name}"')
    return {
        "pendidikan": f"https://www.google.com/search?q={q}+(sekolah+OR+universitas+OR+kampus+OR+alumni)",
        "pekerjaan": f"https://www.google.com/search?q={q}+(perusahaan+OR+karyawan+OR+linkedin)",
        "sosial_media": f"https://www.google.com/search?q={q}+(instagram+OR+facebook+OR+tiktok+OR+twitter)",
        "berita_publik": f"https://www.google.com/search?q={q}+(berita+OR+artikel)",
    }


async def fetch_serpapi(name: str) -> dict | None:
    """Kalau SERPAPI_KEY diisi, ambil hasil search beneran secara otomatis."""
    if not SERPAPI_KEY:
        return None
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                "https://serpapi.com/search",
                params={"q": f'"{name}"', "api_key": SERPAPI_KEY, "num": 10},
            )
            if resp.status_code == 200:
                data = resp.json()
                organic = data.get("organic_results", [])
                return {
                    "source": "SerpApi",
                    "results": [
                        {"title": r.get("title"), "link": r.get("link"), "snippet": r.get("snippet")}
                        for r in organic[:10]
                    ],
                }
    except Exception as e:
        return {"source": "SerpApi", "error": str(e)}
    return None


async def run(name: str) -> dict:
    dorks = build_dork_queries(name)
    serp_result = await fetch_serpapi(name)

    return {
        "query": name,
        "type": "name",
        "note": "Hasil nama bersifat kandidat, perlu verifikasi manual karena nama bisa duplikat.",
        "dork_links": dorks,
        "auto_search_results": serp_result,  # null kalau SERPAPI_KEY belum diisi
    }
