import re
from functools import lru_cache

import httpx
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_deepseek import ChatDeepSeek
from openai import OpenAIError

from ..core.config import config

TOOLS = {
    "get_clinic_information": "Informasi klinik, alamat dan jam buka",
    "get_doctors": "Daftar dokter dan spesialisasi",
    "get_doctor_details": "Profil dokter tertentu",
    "get_available_dates": "Hari praktik, jadwal terdekat",
    "get_available_slots": "Jam tersedia, memilih jadwal atau memulai booking",
    "check_booking": "Pemeriksaan kode booking",
    "small_talk": "Percakapan ringan, candaan atau basa-basi",
    "express_frustration": "Keluhan, ketidakpuasan atau kebingungan terhadap jawaban sebelumnya",
    "request_clarification": "Belum cukup informasi untuk memahami pertanyaan",
    "ask_location": "Lokasi atau arah ke klinik",
    "ask_cost": "Biaya, tarif atau asuransi",
    "doctor_schedule_summary": "Daftar dokter sekaligus jadwal terdekat",
    "refer_previous": "Merujuk ke pilihan sebelumnya tanpa meminta transaksi",
}


# Model memilih operasi. Parameter dan akses data ditentukan oleh dialog server.
tools = [
    {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            },
        },
    }
    for name, description in TOOLS.items()
]


@lru_cache
def model():
    return ChatDeepSeek(
        model=config.deepseek_model,
        api_key=config.deepseek_api_key,
        api_base="https://api.deepseek.com",
        temperature=0,
        timeout=8,
        max_retries=0,
        max_tokens=120,
        extra_body={"thinking": {"type": "disabled"}},
    )


async def classify(safe, step, turns=()):
    if not safe or not config.deepseek_api_key.get_secret_value():
        return ""
    try:
        reply = (
            await model()
            .bind_tools(tools)
            .ainvoke(
                [
                    SystemMessage(
                        content="Asisten administrasi klinik. Pilih satu fungsi baca sesuai permintaan pengguna. Jika tidak jelas jawab klarifikasi. Jangan membuat data atau mengambil keputusan transaksi. Tahap saat ini: "
                        + step
                        + ". Urutan maksud sebelumnya: "
                        + ", ".join(turns[-6:])
                    ),
                    HumanMessage(content=safe),
                ]
            )
        )
        if len(reply.tool_calls) == 1:
            call = reply.tool_calls[0]
            if call["name"] in TOOLS and not call["args"]:
                return call["name"]
    except (OpenAIError, httpx.HTTPError, ValueError, TimeoutError):
        # Kegagalan provider tidak boleh membocorkan input atau menghentikan formulir.
        return ""
    return ""


async def social(intent, step, previous, style):
    # Only internal labels reach the model. Never send raw chat or patient fields.
    if not config.deepseek_api_key.get_secret_value():
        return ""
    task = {
        "greet": "Sapa balik dengan hangat sesuai sapaan.",
        "thanks": "Balas ucapan terima kasih dengan sama-sama dan hangat.",
        "bye": "Balas perpisahan dengan hangat.",
        "chat": "Tanggapi obrolan ringan secara wajar, jangan tawarkan menu.",
        "frustrated": "Akui kekeliruan dengan tenang tanpa menyalahkan pengguna.",
        "disappointed": "Tanggapi kekecewaan dengan empati, tanpa menebak penyebabnya.",
        "fallback": "Minta penjelasan singkat dengan ramah karena pesan belum dipahami.",
    }[intent]
    try:
        answer = (
            await model()
            .bind(temperature=0.55)
            .ainvoke(
                [
                    SystemMessage(
                        content="Petugas WhatsApp klinik, bahasa Indonesia santai dan sopan. Satu kalimat pendek, panggil Kak, maksimal satu emoji. Tanpa nama, angka, informasi medis, fakta layanan, status transaksi, tanda kutip, atau janji. Jangan menawarkan menu. Sistem menambahkan arahan langkah berikutnya."
                    ),
                    HumanMessage(
                        content=f"{task} Sapaan: {style}. Tahap: {step}. Enam maksud terakhir: {previous}."
                    ),
                ]
            )
        )
    except (OpenAIError, httpx.HTTPError, ValueError, TimeoutError):
        return ""
    line = answer.content.strip() if isinstance(answer.content, str) else ""
    if not re.fullmatch(
        r"[\w ,.!?'-]{3,115}[👋😊🙏🙂✨]?[.!?]?", line
    ) or not re.search(r"\bkak\b", line, re.IGNORECASE):
        return ""
    if re.search(
        r"\d|booking|obat|diagnos|jadwal|pukul|dokter|terdaftar|konfirmasi|bayar|transfer|pasien|berhasil|reservasi|janji|tersedia|batal|periksa|nik\b|alamat|kode|data|buka|tutup",
        line,
        re.IGNORECASE,
    ):
        return ""
    return line
