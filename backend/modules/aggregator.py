"""
Aggregator: pilih modul sesuai query_type, jalankan, return dict siap disimpan.
"""
from backend.modules import email_recon, username_recon, phone_recon, name_recon


async def run_recon(query_type: str, query_value: str) -> dict:
    if query_type == "email":
        result = await email_recon.run(query_value)
        # auto-lanjut cek username kandidat dari email
        candidates = result.get("username_candidates", [])
        if candidates:
            result["username_check"] = await username_recon.run(candidates[0])
        return result

    elif query_type == "username":
        return await username_recon.run(query_value)

    elif query_type == "phone":
        return await phone_recon.run(query_value)

    elif query_type == "name":
        return await name_recon.run(query_value)

    else:
        raise ValueError(f"query_type tidak dikenal: {query_type}")
