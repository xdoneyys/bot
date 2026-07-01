"""
Bot Telegram (aiogram v3).
Command:
  /email    <email>
  /phone    <nomor>
  /name     <nama>
  /username <username>

Bot cuma jadi trigger -> panggil backend FastAPI -> poll status -> kirim hasil.
"""
import os
import asyncio
import logging
import httpx

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN belum di-set di environment variable")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


async def submit_job(telegram_id: str, telegram_username: str | None, query_type: str, query_value: str) -> str:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            f"{BACKEND_URL}/jobs",
            json={
                "telegram_id": telegram_id,
                "telegram_username": telegram_username,
                "query_type": query_type,
                "query_value": query_value,
            },
        )
        resp.raise_for_status()
        return resp.json()["report_id"]


async def poll_result(report_id: str, timeout: int = 60) -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        elapsed = 0
        while elapsed < timeout:
            resp = await client.get(f"{BACKEND_URL}/jobs/{report_id}")
            data = resp.json()
            if data["status"] in ("done", "failed"):
                return data
            await asyncio.sleep(2)
            elapsed += 2
        return {"status": "timeout"}


def format_email_result(data: dict) -> str:
    result = data.get("result") or {}
    breach = result.get("breach_check", {})
    lines = [f"🔎 *Hasil recon email:* `{data['query_value']}`", ""]

    if breach.get("found"):
        names = [b.get("breach", b) if isinstance(b, dict) else b for b in breach.get("breaches", [])]
        lines.append(f"⚠️ Ditemukan di *{len(names)}* breach data.")
    elif breach.get("error"):
        lines.append(f"⚠️ Breach check error: {breach['error']}")
    else:
        lines.append("✅ Tidak ditemukan di breach data (XposedOrNot).")

    uc = result.get("username_check")
    if uc:
        found = [r["platform"] for r in uc.get("results", []) if r.get("found")]
        lines.append("")
        lines.append(f"👤 Kandidat username: `{result['username_candidates'][0]}`")
        if found:
            lines.append(f"Ditemukan aktif di: {', '.join(found)}")
        else:
            lines.append("Tidak ditemukan di platform yang dicek.")

    return "\n".join(lines)


def format_username_result(data: dict) -> str:
    result = data.get("result") or {}
    found = [r for r in result.get("results", []) if r.get("found")]
    lines = [f"🔎 *Hasil recon username:* `{data['query_value']}`", ""]
    if found:
        lines.append(f"Ditemukan di {len(found)} platform:")
        for r in found:
            lines.append(f"• {r['platform']} — {r['url']}")
    else:
        lines.append("Tidak ditemukan di platform yang dicek.")
    return "\n".join(lines)


def format_phone_result(data: dict) -> str:
    result = data.get("result") or {}
    parsed = result.get("parsed", {})
    lines = [f"🔎 *Hasil recon nomor:* `{data['query_value']}`", ""]
    if parsed.get("valid"):
        lines.append(f"Nomor valid: {parsed['e164']}")
        lines.append(f"Negara: {parsed.get('country')}")
        lines.append(f"Operator: {parsed.get('carrier')}")
        lines.append("")
        lines.append("🔗 Link pencarian lanjutan:")
        for label, link in result.get("dork_links", {}).items():
            lines.append(f"• {link}")
    else:
        lines.append("Nomor tidak valid / tidak bisa diparse.")
    return "\n".join(lines)


def format_name_result(data: dict) -> str:
    result = data.get("result") or {}
    lines = [f"🔎 *Hasil recon nama:* `{data['query_value']}`", ""]
    lines.append("🔗 Link pencarian per kategori:")
    for label, link in result.get("dork_links", {}).items():
        lines.append(f"• {label}: {link}")

    auto = result.get("auto_search_results")
    if auto and auto.get("results"):
        lines.append("")
        lines.append("📄 Hasil pencarian otomatis:")
        for r in auto["results"][:5]:
            lines.append(f"• {r['title']}\n  {r['link']}")
    lines.append("")
    lines.append("⚠️ _Catatan: hasil nama bersifat kandidat, perlu verifikasi manual._")
    return "\n".join(lines)


FORMATTERS = {
    "email": format_email_result,
    "username": format_username_result,
    "phone": format_phone_result,
    "name": format_name_result,
}


async def handle_recon(message: Message, query_type: str, query_value: str):
    if not query_value:
        await message.answer(f"Format: `/{query_type} <nilai>`", parse_mode="Markdown")
        return

    processing_msg = await message.answer("⏳ Sedang mengumpulkan data, tunggu sebentar...")

    try:
        report_id = await submit_job(
            telegram_id=str(message.from_user.id),
            telegram_username=message.from_user.username,
            query_type=query_type,
            query_value=query_value,
        )
        data = await poll_result(report_id)

        if data.get("status") == "timeout":
            await processing_msg.edit_text("⏱️ Proses terlalu lama, coba cek lagi nanti ya.")
            return
        if data.get("status") == "failed":
            await processing_msg.edit_text(f"❌ Gagal: {data.get('error')}")
            return

        text = FORMATTERS[query_type](data)
        await processing_msg.edit_text(text, parse_mode="Markdown", disable_web_page_preview=True)

    except Exception as e:
        logger.exception("Error saat proses recon")
        await processing_msg.edit_text(f"❌ Terjadi error: {e}")


@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "👋 *OSINT Recon Bot*\n\n"
        "Command yang tersedia:\n"
        "`/email <alamat email>`\n"
        "`/phone <nomor telepon>`\n"
        "`/name <nama lengkap>`\n"
        "`/username <username>`\n\n"
        "Contoh: `/email johndoe@gmail.com`",
        parse_mode="Markdown",
    )


@dp.message(Command("email"))
async def cmd_email(message: Message):
    value = message.text.replace("/email", "", 1).strip()
    await handle_recon(message, "email", value)


@dp.message(Command("phone"))
async def cmd_phone(message: Message):
    value = message.text.replace("/phone", "", 1).strip()
    await handle_recon(message, "phone", value)


@dp.message(Command("name"))
async def cmd_name(message: Message):
    value = message.text.replace("/name", "", 1).strip()
    await handle_recon(message, "name", value)


@dp.message(Command("username"))
async def cmd_username(message: Message):
    value = message.text.replace("/username", "", 1).strip()
    await handle_recon(message, "username", value)


async def main():
    logger.info("Bot starting...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
