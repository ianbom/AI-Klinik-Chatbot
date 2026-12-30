import json
import re
from typing import TypedDict
from uuid import UUID

from langgraph.graph import END, START, StateGraph
from sqlalchemy import select

from ..core.database import sessions
from ..core.security import cipher
from ..models import Doctor, Draft, Inbox, Message, Settings
from . import ai
from .dialog import YES, Dialog, current
from .parse import (
    CODE,
    MEDICAL,
    PERSONAL,
    URGENT,
    calendar,
    choice_number,
    clock,
    invalid_schedule,
    match_doctors,
    missing_specialty,
    preference,
    requested_name,
    sanitize,
)


class State(TypedDict, total=False):
    event_id: str
    conversation_id: str
    draft_id: str | None
    step: str
    intent: str
    opening: str
    turns: list[str]
    doctor_id: str | None
    selected_date: str | None
    selected_hour: str | None
    awaiting_confirmation: bool
    revision: int
    missing_fields: list[str]


PUBLIC = {
    "get_clinic_information": "clinic",
    "get_doctors": "doctors",
    "get_doctor_details": "profile",
    "get_available_slots": "schedule",
    "get_available_dates": "schedule",
    "check_booking": "lookup",
    "small_talk": "chat",
    "express_frustration": "frustrated",
    "request_clarification": "fallback",
    "ask_location": "location",
    "ask_cost": "cost",
    "doctor_schedule_summary": "overview",
    "refer_previous": "reference",
}


GREET = re.compile(
    r"(?:h+[ae]l+o+|hal+ow|h[ae]i+|hi+|hlo|wo[ei]+|oi+|hei|ping|permisi|assalam(?:u| )?alaikum|(?:selamat |met )?(?:pagi|siang|sore|malam))"
)
SOCIAL = {
    "greet": "Halo, Kak! 👋",
    "thanks": "Sama-sama, Kak! Semoga sehat selalu 😊",
    "bye": "Sampai jumpa, Kak! 👋",
    "chat": "Ada, Kak 😊 Ada yang mau ditanyakan?",
    "frustrated": "Maaf, Kak, tadi saya salah menangkap maksudnya.",
    "disappointed": "Yah, sayang sekali ya, Kak.",
    "fallback": "Maaf, Kak, boleh dijelaskan sedikit lagi?",
}


def casual(raw):
    s = re.sub(r"[^\w\s]+", " ", raw.casefold()).strip()
    return re.sub(
        r"(?:\s+(?:bos+|boz|bestie|kak+|min+|admin|gan|ya+|dong|dok|sis|bro|bang|mbak|mas|deh|nih))+$",
        "",
        " ".join(s.split()),
    )


def local(raw, step):
    s = raw.casefold().strip().rstrip(".!?")
    if URGENT.search(s):
        return "urgent"
    if MEDICAL.search(s) and not (
        PERSONAL.search(raw)
        and re.search(r"\bnik\s*[:=-]", s)
        and not re.search(r"dosis|diagnos", s)
    ):
        return "medical"
    if re.search(
        r"\b(?:jangan|tidak mau|ga[k]? mau|nggak mau|bukan mau|ga[k]? ?jadi|tidak jadi)\s+(?:di)?batal",
        s,
    ):
        return "keep"
    if re.search(
        r"\b(?:batal\w*|reschedule|ubah|ganti|pindah\w*|geser|jadwal ulang)\b", s
    ) and (
        CODE.search(s)
        or re.search(
            r"booking|pesanan|kemarin|terkonfirmasi|sudah jadi|sudah dikonfirmasi|yang sudah|janji saya|jadwal saya|janji aktif",
            s,
        )
    ):
        return "change"
    if re.search(
        r"\b(?:petugas|resepsionis|manusia|operator|customer service|cs klinik|admin(?:nya)?)\b",
        s,
    ) and not re.fullmatch(r"(?:halo|hai|hi|pagi|siang|sore|malam) admin", s):
        return "admin"
    if re.search(r"\b(?:nik|ktp|identitas|data pribadi|data diri|privasi)\b", s):
        if re.search(
            r"tidak mau|nggak mau|gak mau|ga mau|menolak|keberatan|tanpa |tidak bersedia|enggan|takut kirim|tidak nyaman|nggak nyaman",
            s,
        ):
            return "decline"
        if re.search(
            r"buat apa|untuk apa|apa gunanya|kenapa|mengapa|dipakai|digunakan|wajib|privasi|disimpan|aman|alasan|harus|khawatir|berapa lama|fungsi",
            s,
        ):
            return "privacy"
    if PERSONAL.search(raw) or re.search(r"\d{10,}", s) and not CODE.search(s):
        return "identity" if step in {"identity", "review"} else "private"
    short = casual(raw)
    if step == "verify" and CODE.search(s):
        return "verify"
    if step == "blocked" and s not in {"batal", "reset", "mulai ulang"}:
        return "blocked"
    if re.search(
        r"\b(?:pasien (?:lain|berikutnya|kedua)|ganti pasien|beda pasien|untuk orang lain lagi)\b",
        s,
    ):
        return "new_patient"
    if (
        re.search(r"\b(?:slot|jadwal|jam|dokter) (?:yang )?tadi\b", s)
        and not clock(s)
        and not calendar(s)
        and ("?" in raw or re.search(r"slot|jam berapa|siapa|cek|masih ada", s))
    ):
        return "slot_reference"
    if step == "review" and re.search(
        r"\b(?:saya |aku |ya |iya )?(?:konfirmasi|setuju|sudah sesuai|sudah benar|iya benar)\b",
        s,
    ):
        if "?" in raw or re.search(
            r"\b(?:belum|jangan|tidak|bukan|salah|ga|gak|nggak|apa|apakah|kapan|cara|kalau|mungkin|nanti|bisa|lama|sebelumnya|batal|kecuali|tapi)\b",
            s,
        ):
            return "review_check"
        if clock(s) or re.search(r"\b(?:drg?|dokter)\b", s):
            return "confirm_details"
    if re.search(
        r"mulai dari mana|langkah pertama|pertama kali|cara (?:daftar|booking|pesan)|bagaimana (?:daftar|memesan)",
        s,
    ) and not clock(s):
        return "guide"
    if re.search(r"\b(?:nggak|gak|ga|tidak) jadi\b.*\bbatalin\b",s):
        return "cancel"
    if step != "identity" and invalid_schedule(s):
        return "invalid_schedule"
    if clock(s) and not CODE.search(s):
        if step=="review" and re.search(r"\b(?:iya|ya|benar|setuju|konfirmasi)\b",s) and not re.search(r"\b(?:pilih|ambil|ubah|ganti)\b",s):
            return "review_check"
        if re.search(
            r"\b(?:belum mau|hanya tanya|baru tanya|cuma tanya|jangan|tidak jadi|tidak mau|bukan|masih ada|masih tersedia)\b",
            s,
        ):
            return "check_slot"
        if re.search(
            r"\b(?:pilih|ambil|pesan|booking|daftar|pesankan|ambilkan|ganti ke|pindah ke)\b",
            s,
        ) and "?" not in raw and not re.search(r"\b(?:apakah|bisa|boleh|gimana|bagaimana|belum|batal|tidak|nggak)\b", s):
            return "select_slot"
        if re.search(r"yang jam .* (?:boleh|aja|saja|ya)(?:\b|,)", s) and ("?" not in raw or "cara daftar" in s):
            return "select_slot"
        if "?" in raw or re.search(
            r"\b(?:ada|cek|tersedia|kosong|bisa|praktik|praktek|kapan)\b", s
        ):
            return "check_slot"
        if step in {"start", "date", "doctor"}:
            return "check_slot"
    if re.search(
        r"\b(?:klinik(?:nya)? buka|buka hari|jam buka|jam operasional|jam tutup)\b", s
    ):
        return "clinic" if "jam buka klinik" in s else "hours"
    if re.search(
        r"\b(?:dua poli|keduanya|kedua dokter|dua spesialis|bandingkan|bedanya|perbedaan)\b",
        s,
    ) and re.search(r"dokter|poli|spesialis", s):
        return "compare"
    if re.search(
        r"\b(?:ganti|pindah|ubah|pilih)\s+(?:ke |sama )?(?:dokter|drg?\.?)(?: lain)?\b",
        s,
    ) and not re.search(r"booking|sudah", s):
        return "switch"
    if re.search(
        r"\b(?:apa|bagaimana|gimana|boleh|bisa|cara)\b.*\bbatal|\bbatal\w*.*\b(?:bisa|gimana|caranya)\b",
        s,
    ) or ("?" in raw and "batal" in s):
        return "change"
    if re.search(
        r"\b(?:(?:ga+k?|nggak|ngga|gk|tidak|tak)\s*jadi|batal(?:kan)?(?: saja| aja| dulu)?|urung)\b",
        s,
    ) and not re.search(
        r"batal(?:kan)? (?:jadwal|janji|reservasi)|bisa batal|cara batal", s
    ):
        return "cancel"
    if re.search(
        r"\b(?:nanti dulu|nanti aja|sebentar dulu|tunggu dulu|jeda|pikir[ -]?pikir|lanjut nanti|tunda dulu|bentar dulu)\b",
        s,
    ):
        return "pause"
    if re.fullmatch(
        r"(?:ya |oke |saya |mau )*(?:lanjut(?:kan)?(?: yang tadi| lagi| booking)?|jadi(?: deh)?|lanjutkan proses|teruskan)",
        short,
    ):
        return "resume"
    if re.fullmatch(
        r"(?:tolong |coba )?(?:ulang(?:i)?(?: lagi| yang tadi)?|kirim ulang|lihat lagi|tampilkan lagi)",
        short,
    ):
        return "repeat"
    if re.search(
        r"\b(?:bingung|kok (?:ga|gak|nggak|tidak) (?:paham|ngerti|nyambung)|ribet|salah paham|ga ngerti|maksudnya (?:apa|gimana)|kurang paham|jawabannya sama|kok lama)\b",
        s,
    ):
        return "frustrated"
    if re.search(r"^(?:yah+|duh|kecewa|sayang sekali|kok ga ada)", s) and not re.search(
        r"dokter|dr\.|tanggal|jam|jadwal|spesialis", s
    ):
        return "disappointed"
    if re.fullmatch(
        r"(?:lagi sibuk(?: ga| gak)?|apa kabar|sibuk|ha(?:ha)+|he(?:he)+|wkwk\w*|ada orang|tes|min+|admin|kak+|boz)",
        short,
    ):
        return "chat"
    if not short:
        return "fallback"
    if short in {
        "hmm",
        "hmmm",
        "hmmmm",
        "eh",
        "apa",
        "kok",
        "huh",
        "terus",
        "hah",
        "lah",
        "ok deh",
    }:
        return "fallback"
    if short in {
        "iya",
        "oke",
        "ok",
        "ya",
        "sip",
        "baik",
        "mantap",
        "oke sip",
    } and step in {"identity", "verify", "start"}:
        return "ack"
    if re.search(r"\b(?:harga|biaya(?:nya)?|tarif|bayar|bpjs|asuransi|biayanya)\b", s):
        return "cost"
    if step in {"identity", "review"} and re.search(
        r"\b(?:salah|koreksi|ubah|perbaiki|ganti)\b.*\b(?:nik|nama|lahir|alamat|kelamin|data)\b",
        s,
    ):
        return "edit"
    if re.search(
        r"\b(?:lokasi(?:nya)?|posisi(?:nya)?|alamat(?:nya)?)\b", short
    ) and not re.search(r"\b(?:jl|jalan|rt|rw)\b", s):
        return "location"
    if re.search(
        r"\b(?:untuk|buat|daftarin|daftarkan|atas nama)\s+(?:ibu|bapak|ayah|anak|adik|kakak|istri|suami|keluarga|orang lain|teman)\b",
        s,
    ) and not re.search(r"dokter|jam |tanggal", s):
        return "family"
    if re.search(r"\b(?:cek|periksa|lihat|status|masuk|sudah|udah)\b", s) and re.search(
        r"\b(?:pesanan|booking|reservasi|order)(?:nya)?\b", s
    ):
        return "lookup"
    if re.search(r"\b(?:beda(?:nya)?|bandingkan|perbedaan|lebih bagus)\b", s):
        return "compare"
    directory = re.search(
        r"\b(?:daftar dokter|dokter(?:nya)? (?:apa|siapa) (?:saja|aja)|siapa (?:saja|aja) dok|ada dokter apa|semua dokter|dokter apa aja|dokter apa saja|dokter mana saja|siapa yang (?:praktik|praktek|jaga)|siapa dokter(?:nya)? (?:aja|saja)|dokter yang (?:ada|tersedia))",
        s,
    )
    agenda = re.search(
        r"\b(?:jadwal(?:nya)?|praktek|praktik|jaga|kapan|jam berapa|besok|hari ini|lusa|terdekat)\b",
        s,
    )
    if directory:
        return "overview" if agenda else "doctors"
    if re.search(
        r"\b(?:jam buka|klinik(?:nya)? (?:buka|tutup)|jam operasional|kontak klinik|info klinik|buka sampai|buka jam|tutup jam|nomor klinik)\b",
        s,
    ):
        return "clinic"
    if (
        re.search(
            r"\b(?:yang tadi|dokter tadi|sebelumnya|tadi itu|yang itu|itu aja|itu saja)\b",
            s,
        )
        and not agenda
        and not clock(s)
        and not choice_number(s)
    ):
        return "reference"
    if re.search(
        r"\b(?:selain itu|alternatif|yang lain|ada lagi|opsi lain|jam lain|tanggal lain)\b",
        s,
    ):
        return "alternatives"
    if step in {"identity", "review", "verify", "correct"} and re.search(
        r"\b(?:drg?|dokter(?:nya)?|spesialis|jadwalnya)\b", s
    ):
        return "availability" if agenda else "profile"
    if GREET.fullmatch(short) or (
        short and all(GREET.fullmatch(word) for word in short.split())
    ):
        return "greet"
    if re.fullmatch(
        r"(?:oke? |baik |sip |siap )?(?:ma+kasi+h*|makasih|terima ?kasih|tengkyu|thanks?|thank you|thx|mksh|trims|tks)(?: banyak| banget)?",
        short,
    ):
        return "thanks"
    if short in {
        "dadah",
        "sampai jumpa",
        "bye",
        "selamat tinggal",
        "sudah cukup",
        "itu saja",
    }:
        return "bye"
    if short in {
        "menu",
        "help",
        "bantuan",
        "tolong",
        "bisa bantu",
        "mau tanya",
        "boleh tanya",
    }:
        return "help"
    if s in {"mulai ulang", "reset", "mulai lagi"}:
        return "restart"
    if s in {"batal", "batalkan proses", "batal proses"} or (
        step == "review" and s == "4"
    ):
        return "cancel"
    if s in {"kembali", "balik", "ganti jadwal"} or (step == "review" and s == "3"):
        return "back"
    if re.search(r"(batalkan|batal|ubah jadwal|reschedule|pindahkan|ganti jadwal)", s):
        return "change"
    if (
        step == "review"
        and "?" not in raw
        and (s in YES or re.sub(r"[, ]+(?:kak|min|ya)$", "", s) in YES)
    ):
        return "confirm"
    if (
        (step == "review" and s == "2")
        or step in {"review", "identity"}
        and s
        in {
            "perbaiki data",
            "ubah data",
            "koreksi",
            "perbaiki",
        }
    ):
        return "edit"
    if CODE.search(s) or re.search(
        r"(cek|periksa|status|kode)\s+(?:kode |status )?(booking|order|pesanan|reservasi)",
        s,
    ):
        return "lookup"
    if re.search(
        r"profil|siapa dok|dokter(nya)? siapa|lulusan|pengalaman|tentang (dr|dokter)", s
    ):
        return "profile"
    if re.search(
        r"jam buka|alamat(?:nya)? (?:klinik|di mana|dimana)|lokasi klinik|kontak klinik|info klinik|klinik(?:nya)? (?:buka|di mana|dimana|tutup)|jam operasional|^lokasi\??$",
        s,
    ):
        return "clinic"
    if step in {"identity", "review", "verify", "correct"}:
        if clock(s) or (calendar(s) and ("?" in raw or "bisa" in s)):
            return "availability"
        if re.search(
            r"\b(?:jadwal|jadwl|jdwl|praktik|praktek|slot|jam berapa|dokter apa)\b", s
        ):
            return "availability"
        if (
            "?" in raw
            or re.match(
                r"^(?:apa|apakah|kapan|kenapa|bagaimana|gimana|berapa|boleh|bisa|mau tanya|tolong|kok|dimana|di mana)\b",
                s,
            )
            or GREET.fullmatch(short.split(" ")[0])
        ):
            return "fallback"
    if step == "verify":
        return "verify" if s.startswith("bk-") else "fallback"
    if step == "correct":
        return "correct"
    if step == "identity":
        if re.search(
            r"\b(?:mau (?:cek|pesan|booking)|dokter (?:gigi|umum|anak)|biaya|tarif|harganya|jam berapa|tanya dulu|bisa bantu|kliniknya)\b",
            s,
        ):
            return "fallback"
        if short in YES or short in {
            "sip",
            "siap",
            "nanti",
            "sebentar",
            "tunggu",
            "belum",
            "tidak",
        }:
            return "fallback"
        return "identity"
    if step == "review":
        return "fallback"
    if step in {"hour", "date"} and (
        short in YES
        or short in {"boleh", "ambil itu", "ambil aja", "iya aja"}
        or re.search(
            r"\b(?:jam lain|tanggal lain|lihat semua|semua jam|jam berapa saja|tampilkan semua)\b",
            s,
        )
    ):
        return "schedule"
    if preference(s) or s.isdecimal() or clock(s) or choice_number(s):
        return "schedule"
    return None


async def route(state: State):
    async with sessions() as db:
        event = await db.get(Inbox, UUID(state["event_id"]))
        if event.state != "pending":
            return {"intent": "done"}
        raw = cipher.decrypt(event.payload_cipher).decode()
        draft = await current(db, event.conversation_id)
        step = draft.step if draft else "start"
        doctors = (await db.scalars(select(Doctor).where(Doctor.active))).all()
    context = json.loads(cipher.decrypt(draft.payload_cipher)) if draft else {}
    turns = state.get("turns", [])[-6:]
    intent = (
        "media"
        if event.media_type
        else await interpret(raw, doctors, step, context, turns)
    )
    if intent in SOCIAL:
        style = (
            casual(raw)[:32]
            if intent == "greet"
            else sanitize(raw, doctors)
            if intent in {"chat", "frustrated", "disappointed"}
            else intent
        )
        opening = await ai.social(intent, step, ", ".join(turns), style)
        if intent == "chat" and "sibuk" in style:
            opening = "Saya di sini, Kak 😊 Ada yang bisa dibantu?"
        if intent == "thanks" and not re.search(
            r"sama|senang|kasih", opening, re.IGNORECASE
        ):
            opening = ""
        if intent == "greet" and not re.search(
            r"\b(?:halo|hai|hi|pagi|siang|sore|malam|salam|waalaikum\w*)\b",
            opening,
            re.IGNORECASE,
        ):
            opening = ""
        return {"intent": intent, "step": step, "opening": opening or SOCIAL[intent]}
    return {"intent": intent, "step": step}


async def interpret(raw, doctors, step, context, turns):
    intent = local(raw, step)
    s = raw.casefold().strip().rstrip(".!?")
    if context.get("conflict") and intent not in {"urgent","medical","change","admin","cancel","privacy","decline"} and not CODE.search(s) and re.search(r"booking.*(?:masuk|tercatat|jadi|belum)|belum.*kode|status.*(?:tadi|draf)",s):
        return "draft_status"
    if (
        intent in {None, "profile", "switch", "availability", "schedule", "fallback"}
        and (
            re.search(r"\b(?:drg?|dokter|poli|spesialis)\b", s)
            or context.get("unknown")
            or step == "doctor"
        )
        and missing_specialty(s, doctors)
    ):
        return "no_specialty"
    if intent in {
        "urgent",
        "medical",
        "change",
        "admin",
        "privacy",
        "decline",
        "new_patient",
        "slot_reference",
        "guide",
        "invalid_schedule",
        "hours",
    }:
        return intent
    if context.get("comparison") and (s in YES or re.search(r"jadwal.*(?:keduanya|dua dokter|mereka|dua-duanya)|^jadwalnya",s)) and not match_doctors(s,doctors):
        return "comparison_schedule"
    if step=="review" and intent=="confirm_details" and context.get("review_interrupted"):
        return "resume"
    if context.get("paused") and intent in {
        "select_slot",
        "confirm_details",
        "ack",
        "confirm",
        "identity",
        "correct",
        "back",
        "verify",
        "edit",
        "switch",
    }:
        return "paused"
    if (
        context.get("suggestions")
        and "?" not in raw
        and (
            s in YES
            or s in {"bukan", "tidak", "bukan keduanya", "ga", "bukan itu"}
            or choice_number(s)
        )
    ):
        return "clarify"
    if (
        intent == "confirm"
        and context.get("review_interrupted")
        and not context.get("unknown")
    ):
        return "resume"
    if context.get("unknown") and intent in {"confirm", "confirm_details"}:
        return "reference"
    if context.get("paused") and intent == "profile":
        return "availability"
    if context.get("paused") and intent == "doctors":
        return "overview"
    if (
        intent == "doctors"
        and re.search(r"\b(?:dokter|drg?)\s+\w+", s)
        and requested_name(s, step)
        and not match_doctors(s, doctors)
    ):
        return "unknown"
    if intent not in {
        None,
        "select_slot",
        "check_slot",
        "identity",
        "schedule",
        "profile",
        "availability",
        "switch",
        "fallback",
    }:
        return intent

    if PERSONAL.search(raw) or CODE.search(raw):
        return intent or "private"
    query = requested_name(
        s,
        "doctor"
        if context.get("unknown")
        and step not in {"identity", "review", "verify", "correct"}
        else step,
    )
    if query and not match_doctors(query, doctors):
        return "unknown"
    if step == "start" and re.fullmatch(r"dokternya siapa|siapa dokternya", s):
        return "doctors"
    if intent == "identity" and re.search(
        r"\b(?:jadwal|siapa|tanya|ngobrol|oke|belum|jangan|mau|tolong|apaan|gimana|ngerti|terus|batal|bisa|makasih|maaf|lupa|bentar|nomornya|lanjut|dok|kak|bestie|kenapa|sayang|boleh|gajadi)\b",
        s,
    ):
        return "fallback"
    if not intent:
        intent = await public_intent(raw, doctors, step, turns)
    if (
        intent == "schedule"
        and s.isdecimal()
        and step == "start"
        and not context.get("doctor")
    ):
        return "fallback"
    matches = match_doctors(s, doctors)
    if intent == "schedule" and len(matches) > 1:
        return "overview" if "jadwal" in s else "multiple"
    if intent == "schedule" and (
        context.get("paused") or step in {"identity", "review", "verify", "correct"}
    ):
        return "availability"
    if (
        intent == "schedule"
        and re.search(r"jadwal(?:nya)?|praktik|praktek|kapan", s)
        and not matches
        and not context.get("doctor")
    ):
        return "overview"
    if (
        intent == "schedule"
        and not matches
        and not context.get("doctor")
        and step == "start"
        and not context.get("choices")
        and not re.search(r"booking|pesan|reservasi|daftar|janji", s)
    ):
        return "overview"
    return intent


async def public_intent(raw, doctors, step, turns=()):
    safe = sanitize(raw, doctors)
    s = raw.lower()
    matches = match_doctors(s, doctors)
    if (
        re.search(
            r"\b(jadwal(?:nya)?|jadual|jadwl|jdwl|jadwall|praktek|praktik|booking|boking|book|reservasi|pesan|janji|slot|kosong|hari apa|kapan|tersedia|mau daftar|mau kontrol|ambil jam)\b",
            s,
        )
        or calendar(s)
        or matches
    ):
        intent = "schedule"
    elif re.search(
        r"\b(?:dokter|doktr|dokterr|dokter2|dokteran|dokternya|spesialis|spesialisasi)\b",
        s,
    ):
        intent = "doctors"
    elif s in YES or "konfirmasi" in s:
        intent = "fallback"
    else:
        intent = (
            PUBLIC.get(await ai.classify(safe, step, turns), "fallback")
            if safe
            else "fallback"
        )
    return intent


async def process(state: State):
    from .parse import FIELDS

    async with sessions.begin() as db:
        event = await db.get(Inbox, UUID(state["event_id"]), with_for_update=True)
        if event.state != "pending":
            return {}
        cid = event.conversation_id
        draft = await current(db, cid)
        if not draft:
            draft = Draft(
                conversation_id=cid, payload_cipher=cipher.encrypt(b"{}"), step="start"
            )
            db.add(draft)
            await db.flush()
        doctors = (
            await db.scalars(select(Doctor).where(Doctor.active).order_by(Doctor.name))
        ).all()
        settings = await db.scalar(select(Settings))
        dialog = Dialog(db, draft, doctors, settings)
        raw = cipher.decrypt(event.payload_cipher).decode()
        intent = state["intent"]
        dialog.recent = list(
            (
                await db.scalars(
                    select(Message.text)
                    .where(Message.conversation_id == cid, Message.direction == "out")
                    .order_by(Message.created_at.desc())
                    .limit(3)
                )
            ).all()
        )
        if draft.step == "review" and intent not in {
            "confirm_details",
            "review_check",
            "identity",
            "confirm",
            "edit",
            "cancel",
            "resume",
            "fallback",
        }:
            dialog.state["review_interrupted"] = True
        if intent not in {"compare","comparison_schedule","clinic","hours","location","cost","privacy"}:
            dialog.state.pop("comparison",None)
        dialog.intent = intent
        if intent != "repeat":
            dialog.state.pop("repeat_text", None)
        dialog.previous = state.get("turns", [])[-6:]
        if intent in {"fallback", "frustrated"}:
            dialog.state["failures"] = dialog.state.get("failures", 0) + 1
        else:
            dialog.state.pop("failures", None)
        if intent not in {
            "unknown",
            "clarify",
            "fallback",
            "frustrated",
            "disappointed",
            "reference",
        }:
            dialog.state.pop("suggestions", None)
            dialog.state.pop("unknown", None)
        if intent in SOCIAL:
            dialog.social(intent, state["opening"])
        elif intent == "private":
            dialog.reply(
                "Pilih dokter dan jadwal terlebih dahulu sebelum mengirim data pasien."
            )
        elif intent == "blocked":
            dialog.reply("Verifikasi dibatasi. " + dialog.admin)
        else:
            await dialog.handle(raw, intent)
        event.state = "done"
        return {
            "turns": (dialog.previous + [intent + "/" + draft.step])[-6:],
            "draft_id": str(draft.id),
            "step": draft.step,
            "doctor_id": dialog.state.get("doctor"),
            "selected_date": dialog.state.get("day"),
            "selected_hour": dialog.state.get("hour"),
            "revision": draft.revision,
            "missing_fields": [k for k in FIELDS if k not in dialog.fields],
            "awaiting_confirmation": draft.step == "review",
        }


def graph(checkpointer):
    flow = StateGraph(State)
    flow.add_node("route_intent", route)
    flow.add_edge(START, "route_intent")
    routes = {
        "urgent": "escalate",
        "medical": "escalate",
        "admin": "escalate",
        "check_slot": "search_schedule",
        "select_slot": "search_schedule",
        "confirm_details": "confirm_booking",
        "clinic": "clinic_information",
        "availability": "search_schedule",
        "doctors": "doctor_information",
        "profile": "doctor_information",
        "unknown": "doctor_information",
        "multiple": "doctor_information",
        "no_specialty": "doctor_information",
        "clarify": "doctor_information",
        "overview": "doctor_information",
        "schedule": "search_schedule",
        "identity": "collect_identity",
        "verify": "verify_patient",
        "correct": "verify_patient",
        "confirm": "confirm_booking",
        "lookup": "check_booking",
        "done": END,
    }
    for name in set(routes.values()) - {END} | {"respond"}:
        flow.add_node(name, process)
        flow.add_edge(name, END)
    flow.add_conditional_edges(
        "route_intent", lambda s: routes.get(s["intent"], "respond")
    )
    return flow.compile(checkpointer=checkpointer)
