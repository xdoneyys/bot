"""
Modul PHONEINT.
MVP: validasi & parsing nomor (negara, operator, tipe) pakai library `phonenumbers`
(data statis, gratis, tanpa API key) + dork-link generator untuk pencarian lanjutan.
"""
import urllib.parse
import phonenumbers
from phonenumbers import carrier, geocoder, number_type


def parse_number(raw_number: str) -> dict:
    try:
        parsed = phonenumbers.parse(raw_number, "ID")  # default region Indonesia
        if not phonenumbers.is_valid_number(parsed):
            return {"valid": False, "raw": raw_number}

        return {
            "valid": True,
            "e164": phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164),
            "country": geocoder.description_for_number(parsed, "id"),
            "carrier": carrier.name_for_number(parsed, "id") or "Tidak diketahui",
            "number_type": str(number_type(parsed)),
        }
    except phonenumbers.NumberParseException as e:
        return {"valid": False, "raw": raw_number, "error": str(e)}


def build_dork_queries(number_variants: list[str]) -> dict:
    dorks = {}
    for n in number_variants:
        q = urllib.parse.quote(f'"{n}"')
        dorks[n] = f"https://www.google.com/search?q={q}+(whatsapp+OR+telegram+OR+marketplace)"
    return dorks


async def run(raw_number: str) -> dict:
    parsed = parse_number(raw_number)
    variants = []
    if parsed.get("valid"):
        variants = [parsed["e164"], parsed["e164"].replace("+", "")]

    dorks = build_dork_queries(variants) if variants else {}

    return {
        "query": raw_number,
        "type": "phone",
        "parsed": parsed,
        "dork_links": dorks,
        "note": "Cek WhatsApp secara manual (lihat foto profil/status) untuk konfirmasi identitas.",
    }
