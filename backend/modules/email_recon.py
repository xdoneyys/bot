"""
Modul EMAILINT.
Sumber gratis/no-key dulu buat MVP:
- XposedOrNot (breach check, public API, no key)
- Ekstraksi username dari local-part email buat lanjut ke username_recon
"""
import httpx

XPOSEDORNOT_API = "https://api.xposedornot.com/v1/check-email/{email}"


async def check_breach_xposedornot(email: str) -> dict:
    """Cek apakah email pernah muncul di breach, via XposedOrNot public API."""
    url = XPOSEDORNOT_API.format(email=email)
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url)
            if resp.status_code == 200:
                data = resp.json()
                breaches = data.get("breaches", [[]])
                flat = [b for group in breaches for b in group] if breaches else []
                return {
                    "source": "XposedOrNot",
                    "found": len(flat) > 0,
                    "breaches": flat,
                }
            elif resp.status_code == 404:
                return {"source": "XposedOrNot", "found": False, "breaches": []}
            else:
                return {"source": "XposedOrNot", "error": f"HTTP {resp.status_code}"}
    except Exception as e:
        return {"source": "XposedOrNot", "error": str(e)}


def guess_usernames_from_email(email: str) -> list[str]:
    """Tebak kemungkinan username dari local-part email untuk dicek di username_recon."""
    local_part = email.split("@")[0]
    candidates = {local_part}
    for sep in [".", "_", "-"]:
        if sep in local_part:
            candidates.add(local_part.replace(sep, ""))
            candidates.add(local_part.split(sep)[0])
    return list(candidates)


async def run(email: str) -> dict:
    breach_result = await check_breach_xposedornot(email)
    username_guesses = guess_usernames_from_email(email)

    return {
        "query": email,
        "type": "email",
        "breach_check": breach_result,
        "username_candidates": username_guesses,
    }
