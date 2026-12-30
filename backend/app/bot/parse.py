import re
from datetime import date, datetime, timedelta
from difflib import SequenceMatcher

from ..core.config import WIB

FIELDS = {
    "nik": "NIK",
    "name": "Nama lengkap",
    "birth_date": "Tanggal lahir",
    "gender": "Jenis kelamin",
    "address": "Alamat",
}
KEYS = {
    "nik": "nik",
    "nama": "name",
    "nama lengkap": "name",
    "tanggal lahir": "birth_date",
    "tgl lahir": "birth_date",
    "ttl": "birth_date",
    "jenis kelamin": "gender",
    "kelamin": "gender",
    "jk": "gender",
    "gender": "gender",
    "alamat": "address",
}
MONTHS = [
    "januari",
    "februari",
    "maret",
    "april",
    "mei",
    "juni",
    "juli",
    "agustus",
    "september",
    "oktober",
    "november",
    "desember",
]
DAYS = ["senin", "selasa", "rabu", "kamis", "jumat", "sabtu", "minggu"]
MONTH_NUMBERS = {
    alias: n for n, month in enumerate(MONTHS, 1) for alias in (month, month[:3])
}
MONTH_NUMBERS.update(ags=8, agst=8, sept=9, febr=2, nop=11, nopember=11)
PERSONAL = re.compile(
    r"\b(" + "|".join(KEYS).replace(" ", r"[ \t]+") + r")[ \t]*[:=\-][ \t]*",
    re.IGNORECASE,
)
GENDERS = {
    **dict.fromkeys(
        (
            "l",
            "laki",
            "laki laki",
            "lakilaki",
            "laki2",
            "lelaki",
            "pria",
            "cowok",
            "cowo",
        ),
        "Laki-laki",
    ),
    **dict.fromkeys(("p", "perempuan", "wanita", "cewek", "cewe"), "Perempuan"),
}
ORDINALS = [
    "pertama",
    "kedua",
    "ketiga",
    "keempat",
    "kelima",
    "keenam",
    "ketujuh",
    "kedelapan",
    "kesembilan",
    "kesepuluh",
    "kesebelas",
    "keduabelas",
    "ketigabelas",
    "keempatbelas",
    "kelimabelas",
]


def choice_number(text):
    words = text.replace(",", " ").split()
    while words and words[-1] in {"aja", "saja", "ya", "kak", "min", "dong"}:
        words.pop()
    index = 0
    while index < len(words) and words[index] in {
        "saya",
        "aku",
        "mau",
        "ambil",
        "pilih",
        "yang",
        "nomor",
        "no",
        "no.",
        "opsi",
        "dokter",
    }:
        index += 1
    if index + 1 < len(words) and words[index].isdecimal():
        return None
    token = "".join(words[index:])
    token = re.sub(r"^ke-?(?=\d)", "", token)
    if token.isdecimal() and len(token) <= 2 and len(words[index:]) <= 2:
        return token
    if token in ORDINALS:
        return str(ORDINALS.index(token) + 1)
    return None


def day_label(day, *, weekday=True):
    prefix = f"{DAYS[day.weekday()].title()}, " if weekday else ""
    return f"{prefix}{day.day} {MONTHS[day.month - 1].title()} {day.year}"


def interval(hour):
    h, m = hour.split(":")
    return f"{hour} – {(int(h) + 1) % 24:02}:{m} WIB"


CODE = re.compile(r"\bBK-[A-Z0-9]{4,24}\b", re.IGNORECASE)
URGENT = re.compile(
    r"\b(?:darurat|gawat|emergensi|(?:susah|sulit|kesulitan|tidak bisa|nggak bisa|gak bisa|tak bisa|berhenti|sesak)\s+(?:ber)?na[pf]as|sesak(?: berat)?|(?:nyeri|sakit) dada|dada (?:nyeri|sakit)|pingsan|tak sadarkan diri|tidak (?:sadarkan diri|sadar|merespons)|kejang|tersedak|overdosis|(?:perdarahan|pendarahan) (?:hebat|banyak)|muntah darah|bunuh diri)\b",
    re.IGNORECASE,
)
MEDICAL = re.compile(
    r"\b(diagnos\w*|takaran|berapa mg|berapa ml|obat\w*|gejala|dosis|penyakit apa|resep|terapi|demam|sakit|nyeri|hasil lab|pusing|batuk|mual|sesak|darah tinggi)\b",
    re.IGNORECASE,
)


def today():
    return datetime.now(WIB).date()


def calendar(text, birth=False):
    s = text.lower().replace("jum'at", "jumat")
    now = today()
    if not birth:
        if "lusa" in s:
            return now + timedelta(days=2)
        if "besok" in s or "bsk" in s:
            return now + timedelta(days=1)
        if "hari ini" in s or "sekarang" in s:
            return now
    try:
        m = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", s)
        if m:
            return date(*map(int, m.groups()))
        m = re.search(r"\b(\d{1,2})[/-](\d{1,2})(?:[/-](\d{4}))?\b", s)
        if m:
            d, mo, y = m.groups()
        else:
            m = re.search(
                r"\b(\d{1,2})[\s/-]+("
                + "|".join(MONTH_NUMBERS)
                + r")\.?(?:[\s/-]+(\d{4}))?\b",
                s,
            )
            if m:
                d, mo, y = m.groups()
                mo = MONTH_NUMBERS[mo]
            elif not birth:
                n = re.search(r"(?:tanggal|tgl)\s*(\d{1,2})\b", s)
                if n:
                    day = now.replace(day=int(n[1]))
                    if day < now:
                        day = (now.replace(day=28) + timedelta(days=4)).replace(
                            day=int(n[1])
                        )
                    return day
                for i, name in enumerate(DAYS):
                    if re.search(r"\b" + name + r"\b", s):
                        delta = (i - now.weekday()) % 7
                        return now + timedelta(days=delta or (7 if "depan" in s else 0))
                return None
            else:
                return None
        if birth and not y:
            return None
        day = date(int(y or now.year), int(mo), int(d))
        if not birth and not y and day < now:
            day = day.replace(year=day.year + 1)
        return day
    except ValueError:
        return None


def clock(s):
    s = re.sub(
        r"\b(jam|pukul)\s+(sebelas|sepuluh|sembilan|delapan|tujuh|enam|lima|empat|tiga|dua belas|dua|satu)\b",
        lambda m: (
            m[1]
            + " "
            + str(
                (
                    "",
                    "satu",
                    "dua",
                    "tiga",
                    "empat",
                    "lima",
                    "enam",
                    "tujuh",
                    "delapan",
                    "sembilan",
                    "sepuluh",
                    "sebelas",
                    "dua belas",
                ).index(m[2])
            )
        ),
        s.lower(),
    )
    m = re.search(
        r"(?:\b(?:jam|pukul|pk)\s*|\b(?=\d{1,2}[:.]\d\d\b))(\d{1,2})(?:[.:](\d\d))?\b(?:\s*(pagi|siang|sore|malam))?",
        s.lower(),
    )
    if not m:
        return None
    hour = int(m[1])
    if hour == 12 and m[3] == "malam":
        hour = 0
    elif hour < 12 and m[3] in ("siang", "sore", "malam"):
        hour += 12
    return f"{hour:02}:{m[2] or '00'}"


def invalid_schedule(s):
    hour = clock(s)
    if (hour and (int(hour[:2]) > 23 or int(hour[3:]) > 59)) or re.search(
        r"\b(?:jam|pukul)\s*(?:\d{3,}|\d{1,2}[:.]\d{1,2}\d+|\d{1,2}[:.]\d\b)", s
    ):
        return "Jamnya tidak valid, Kak. Gunakan format 24 jam, misalnya *11.00 WIB*."
    if re.search(
        r"\b(?:\d{1,2}[/\-]\d{1,2}|(?:tgl|tanggal)\s*\d+|\d{1,2}\s+(?:"
        + "|".join(MONTH_NUMBERS)
        + r"))\b",
        s,
    ) and not calendar(s):
        return "Tanggal tidak valid, Kak. Coba tulis tanggal lengkap dengan format DD/MM/YYYY."
    return ""


def extract(text, expected=None):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return {}
    # A pasted form may keep only some labels. Infer positions only in form order.
    order = list(FIELDS)
    starts_with_nik = lines[0].isdigit() or re.match(
        r"nik\s*[:=\-]", lines[0], re.IGNORECASE
    )
    if expected == "name" and len(lines) == 4 and not starts_with_nik:
        order = order[1:]
    if len(lines) > 1 and (starts_with_nik or order[0] == "name"):
        for i, (key, line) in enumerate(zip(order, lines, strict=False)):
            label = PERSONAL.match(line)
            if label:
                if (
                    KEYS[" ".join(label[1].lower().split())] != key
                    or not line[label.end() :].strip()
                ):
                    break
            else:
                lines[i] = f"{FIELDS[key]}: {line}"
        else:
            text = "\n".join(lines)
    matches = list(PERSONAL.finditer(text))
    values = {}
    for i, m in enumerate(matches):
        value = text[
            m.end() : matches[i + 1].start() if i + 1 < len(matches) else None
        ].strip(" ,;\n\r")
        if value:
            values[KEYS[" ".join(m[1].lower().split())]] = value
    if not matches:
        if re.fullmatch(r"[0-9]{16}", text.strip()):
            values["nik"] = text.strip()
        elif (
            len(lines) == 1
            and (gender := GENDERS.get(text.strip().casefold()))
            and expected in {"gender", "birth_date"}
        ):
            values["gender"] = gender
        elif expected:
            values[expected] = text.strip()
    valid = {}
    for k, v in values.items():
        if k == "nik" and not re.fullmatch("[0-9]{16}", v):
            continue
        if k == "gender":
            v = GENDERS.get(re.sub(r"[-\s]+", " ", v.casefold().rstrip(".!")))
            if not v:
                continue
        if k == "birth_date":
            dt = calendar(v, True)
            if not dt or dt > today():
                continue
            v = dt.isoformat()
        if k == "name" and (not re.search(r"[^\W\d_]", v) or re.search(r"\d", v)):
            continue
        if len(v) > (2000 if k == "address" else 140):
            continue
        valid[k] = v
    return valid


def name_tokens(doc):
    name = re.split(r",|\bs\.tr\.|\bsp\.", doc.name.casefold())[0]
    return {
        w
        for w in re.findall(r"[^\W\d_]+", name)
        if w not in {"dr", "dokter", "drg", "prof", "dkk"} and len(w) > 1
    }


def match_doctors(text, doctors):
    tokens = set(re.findall(r"[^\W\d_]+", text.casefold()))
    named = [doc for doc in doctors if name_tokens(doc) & tokens]
    if named:
        return named
    if (
        len(tokens) > 1
        and "anak" in tokens
        and not re.search(
            r"\b(?:dokter|poli|spesialis) anak\b|\banak (?:dan|atau)|\bdan anak\b",
            text.casefold(),
        )
    ):
        tokens.discard("anak")
    return [
        d
        for d in doctors
        if tokens
        & (
            set(re.findall(r"[^\W\d_]+", d.specialty.casefold()))
            - {"dan", "dalam", "penyakit"}
        )
        or (
            " " in d.specialty
            and re.search(
                r"\b" + re.escape(d.specialty.casefold()) + r"\b", text.casefold()
            )
        )
    ]


def requested_name(text, step):
    words = re.findall(r"[^\W\d_]+", text.casefold())
    if not words or len(words) > 60:
        return ""
    titles = {
        "dr",
        "drg",
        "dokter",
        "doktr",
        "dokterr",
        "dokternya",
        "spesialis",
        "poli",
    }
    stops = WORDS | MONTH_NUMBERS.keys() | set(ORDINALS) | titles | COMMON
    for i, word in enumerate(words):
        if word in titles and i + 1 < len(words):
            candidate = words[i + 1]
            if candidate not in stops and len(candidate) >= 2:
                return candidate
    if (
        step == "doctor"
        and len(words) <= 3
        and words[0] not in stops
        and len(words[0]) >= 3
    ):
        return words[0]
    return ""


def similar_doctors(query, doctors):
    scores = []
    for d in doctors:
        best = 0
        for token in name_tokens(d):
            if len(token) < 3 or len(query) < 3:
                continue
            ratio = SequenceMatcher(None, query, token).ratio()
            # Nama pendek seperti Ali/Ale perlu konfirmasi meski berbeda satu huruf.
            if ratio >= 0.74 or (
                len(query) == 3 and token[:2] == query[:2] and len(token) <= 4
            ):
                best = max(best, ratio)
        if best:
            scores.append((best, d))
    return [d for _, d in sorted(scores, key=lambda pair: (-pair[0], pair[1].name))[:2]]


def preference(s):
    if re.search(r"\b(?:akhir pekan|weekend)\b", s):
        return "weekend"
    if clock(s):
        return ""
    m = re.search(
        r"\b(pagi|siang|sore|malam|setelah makan siang|paling awal|terakhir|paling cepat|paling akhir)\b",
        s,
    )
    return m[0] if m else ""


def filtered_hours(day, slots, period):
    if period == "weekend":
        return slots if day.weekday() >= 5 else []
    if period in {"paling cepat", "paling awal"}:
        return slots[:1]
    if period in {"terakhir", "paling akhir"}:
        return slots[-1:]
    start, end = {
        "pagi": (0, 12),
        "siang": (12, 15),
        "setelah makan siang": (13, 18),
        "sore": (15, 18),
        "malam": (18, 24),
    }.get(period, (0, 24))
    return [h for h in slots if start <= int(h[:2]) < end]


COMMON = frozenset(
    re.findall(
        r"[a-z]+",
        "sekaligus keduanya dua-duanya saja pun serta itu tersebut apa apakah aja aj yah yahh nih dong min kak bos boss ya tersebut belum nggak disini sini siapakah spesialisnya nama terbaik mana sama juga praktiknya deh orang satu dua paling cepat kan minta bagaimana masih tgl tanggal besoknya sendiri pertamanya favorit bagus pilih yg bukan yaudah kemarin bahas pengen punya akhir pekan jamnya awal beda bedanya lebih jelaskan bukanya perempuan laki wanita pria semua lainnya atau terakhir mohon jaga baru dulu spesialisasi terus pindah aktif yaa tersedia hmm eh oke sip sudah ok tempat daftar dateng ditempat bebas kapanpun selain ah yaa lain ada kah kalau katanya namanya saja sih apakah tuh jadwalin",
    )
)

SPECIALTY = re.compile(
    r"\b(?:tht|jantung|mata|paru|saraf|syaraf|kandungan|bedah|jiwa|ortopedi|penyakit dalam|kulit|kelamin|gigi|umum|anak|it|urologi|ginjal|tulang|obgyn|lambung|internis|psikiater|psikolog|gizi)\b"
)


def missing_specialty(text, doctors):
    match = SPECIALTY.search(text)
    if match and not match_doctors(match[0], doctors):
        return match[0].upper() if match[0] in {"it", "tht"} else match[0]
    return ""


# Hanya kata administratif yang boleh keluar dari layanan klinik.
WORDS = set(
    (
        "lucu bercanda cerita ngobrol bete susah nanya tanya kurang ngerti mengerti maaf capek kesal terdekat sekitar jalan arah dekat posisi lokasi disini mana letak bayar biayanya berapa mahal murah tolong layanan tolong bingung kabar sibuk lama lambat kenapa susah bantu bantuan ramah maaf jadwalnya dokternya bingung paham kok ribet maaf kecewa ga gak yah kenapa gimana lagi lain dulu nanti lanjut tolong tadi yang ini itu ulang maksudnya makasih terimakasih halo hai selamat siang malam pagi sore salam permisi tolong mau ingin boleh bisa cari ada tersedia kapan siapa saja layanan profil praktek praktik spesialis dokter dr drg jadwal kosong terdekat jam pukul besok bsk lusa hari ini berikutnya minggu depan pilih ambil pesan daftar booking reservasi buat temu periksa kontrol konsultasi klinik buka tutup lokasi dimana info informasi telepon kontak nomor alamat biaya tarif harga berapa pasien cek kode order status saya untuk yang tadi dan dengan di ke dari jadwalkan detail tentang apakah namanya dokter gigi poli anak umum mata penyakit dalam jantung kulit kelamin kandungan saraf ganti batal ubah pindah reschedule terima kasih "
        + " ".join(DAYS)
    ).split()
)


def sanitize(text, doctors):
    if (
        PERSONAL.search(text)
        or CODE.search(text)
        or re.search(r"\d{5}|@|https?://", text)
    ):
        return ""
    allowed = WORDS | {
        w for d in doctors for w in re.findall(r"[a-z]+", d.specialty.lower())
    }
    return " ".join(w for w in re.findall(r"[a-z]+", text.lower()) if w in allowed)[
        :300
    ]
