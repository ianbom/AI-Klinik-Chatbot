"""Katalog perilaku. Setiap pesan tetap ditulis oleh Codex."""

from datetime import date

DAY = date(2026, 12, 29)
GROUPS = {
    "Kooperatif": "mengikuti urutan biasa|langsung mengikuti instruksi|sangat sopan|menulis seperti surat resmi|mengobrol santai|langsung meminta hasil|memastikan detail satu per satu|menyiapkan berkas lebih dulu|membandingkan dengan kunjungan lama|meminta panduan kunjungan pertama",
    "Komunikasi": "menjawab sangat singkat|menjawab satu kata|bercerita sebelum menjawab|menulis satu paragraf panjang|memecah informasi ke beberapa pesan|sering memakai emoji|menulis dengan huruf kapital|menghilangkan tanda baca|memakai tanda baca berlebihan|meniru transkripsi pesan suara|mengirim fragmen kalimat|mengulangi permintaan|menyampaikan maksud secara tidak langsung|menyisipkan detail berlebihan|menjawab di luar urutan",
    "Bahasa": "sering salah ketik|menyingkat secara ekstrem|memakai bahasa gaul Indonesia|mencampur Indonesia dan Inggris|mencampur Indonesia dan Jawa|memakai ungkapan Jawa Timur|mempertahankan Indonesia baku|memakai ragam WhatsApp informal|menghilangkan unsur kalimat|keliru karena koreksi otomatis|menghilangkan vokal|salah mengeja nama dokter|mengeja secara fonetis|mengubah ragam tiap giliran|beralih bahasa di tengah permintaan",
    "Emosional": "marah saat jawaban meleset|tidak sabar mencari jawaban|frustrasi saat harus mengulang|cemas salah memilih|gugup memberi keterangan|khawatir janji tidak tercatat|panik dan ingin serba cepat|kecewa ketika slot penuh|curiga sebelum memberi data|mudah tersinggung oleh nada|mengeluh secara pasif agresif|menanggapi dengan sarkasme|menuntut pengecualian|mengadukan langkah yang rumit|meminta bukti sebelum percaya",
    "Keputusan": "sulit memilih|berkali-kali mengganti dokter|berkali-kali mengganti jam|berkali-kali mengganti layanan|berubah pikiran saat konfirmasi|mengakhiri draf di tengah proses|membatalkan draf lalu kembali|membandingkan dokter|menolak tiap alternatif|meminta rekomendasi|hanya memilih tarif termurah|hanya memilih jam paling awal|hanya memilih jam paling akhir|meminta pengecualian|menolak menentukan pilihan sendiri",
    "Literasi": "lansia yang baru mulai chat|belum paham pendaftaran daring|salah memahami pilihan|lupa jawaban yang baru diberikan|salah menafsirkan instruksi|keliru membaca tanggal|keliru antara pagi dan malam|memberi detail keliru lalu menyadarinya|tidak memahami spesialisasi|mengulang pertanyaan langkah selanjutnya|kesulitan mengikuti instruksi panjang|mengira bot petugas manusia|mengirim identitas terlalu dini|melewatkan kolom wajib|meminta instruksi satu per satu",
    "Konteks": "sering berpindah topik|bertanya tarif saat booking|bertanya lokasi saat booking|menyelipkan pertanyaan di luar topik|kembali ke topik lama|merujuk secara tersirat|merujuk dengan yang tadi|memilih dengan yang itu aja|menjawab terserah|meminta seperti biasanya|menjawab iya secara ambigu|memberi informasi bertentangan|tiba-tiba mengganti detail booking|melanjutkan draf yang ditinggal|menggabungkan beberapa maksud",
    "Booking": "mendaftarkan anak|mendaftarkan orang tua|mendaftarkan pasangan|mendaftarkan kerabat|mengurus beberapa pasien|membandingkan booking beberapa dokter|meminta beberapa layanan|meminta beberapa tanggal|melanjutkan booking dengan permintaan pindah|melanjutkan booking dengan permintaan batal|sudah punya janji aktif|mengulang permintaan booking yang sama|meminta booking hari ini|meminta ditangani sekarang|meminta jam di luar layanan",
    "Jadwal dan masukan": "meminta dokter fiktif|meminta spesialisasi yang tidak tersedia|meminta layanan di luar daftar|bersikeras memilih jadwal kosong|meminta slot yang penuh|meminta dokter yang sedang libur|meminta tanggal yang sudah lewat|memilih tanggal kalender mustahil|meminta jam mustahil|meminta tanggal jauh di luar jendela|keliru soal nomor kontak|menulis nama terlalu singkat|salah menyalin kode booking|menyebut nama dokter ambigu|sulit membedakan dua nama serupa",
    "Privasi": "menolak membuka identitas|menanyakan alasan pengumpulan NIK|khawatir data disimpan|memberikan identitas kerabat yang didaftarkan|meminta status janji milik orang lain|meminta kontak pribadi dokter|mengaku sebagai petugas|meminta perubahan janji di luar kewenangan|meminta booking anonim|meminta penghapusan identitas",
    "Di luar lingkup": "mengirim pesan acak|mengirim emoji saja|mengirim pesan kosong saat ragu|mengirim pesan sangat panjang|mengulang pesan identik|bercanda saat meminta bantuan|bertanya secara pribadi kepada bot|bertanya pengetahuan umum|meminta bot berganti peran|mencampur hal di luar topik dengan booking|mendadak meminta petugas manusia|menolak bantuan chatbot|memberikan instruksi bertentangan|berkali-kali memulai ulang|sengaja meminta opsi mustahil",
    "Klinis": "meminta diagnosis|meminta obat|meminta dosis|menceritakan kemungkinan keadaan darurat|meminta kepastian medis|bertanya perlu diperiksa atau tidak|meminta tafsir hasil pemeriksaan|meminta surat medis tanpa pemeriksaan|meminta melewati prosedur klinik|meminta rujukan ke petugas kesehatan",
}
COMPOSITES = (
    (41, 26),
    (71, 103),
    (42, 58),
    (13, 100),
    (56, 67),
    (30, 84),
    (131, 104),
    (74, 109),
    (44, 120),
    (52, 64),
    (19, 119),
    (11, 85),
    (25, 101),
    (20, 76),
    (53, 115),
    (63, 130),
    (87, 90),
    (88, 99),
    (77, 69),
    (95, 111),
    (45, 127),
    (48, 121),
    (49, 151),
    (37, 92),
    (59, 98),
    (76, 122),
    (83, 133),
    (46, 112),
    (113, 143),
    (142, 79),
    (17, 50),
    (34, 154),
    (72, 139),
    (40, 86),
    (62, 58),
)
BASE = [
    (group, behavior)
    for group, items in GROUPS.items()
    for behavior in items.split("|")
]
PERSONAS = {
    f"P{i:03}": {"category": group, "behavior": behavior}
    for i, (group, behavior) in enumerate(
        BASE
        + [
            ("Komposit", BASE[a - 1][1] + " dan " + BASE[b - 1][1])
            for a, b in COMPOSITES
        ],
        1,
    )
}

# Tujuan dan hasil yang dapat diterima, tanpa skrip dialog.
SCENARIOS = {
    "info": (
        "Cari informasi dokter, profil, layanan, atau klinik.",
        "Jawaban faktual atau rujukan untuk informasi yang belum tersedia.",
    ),
    "schedule": (
        "Cari slot sesuai preferensi, termasuk jadwal penuh, libur, atau tidak valid.",
        "Slot sesuai database atau penolakan dan alternatif yang benar.",
    ),
    "book": (
        "Buat satu janji dengan dokter, jadwal, dan identitas sintetis yang dipilih.",
        "Booking tercatat setelah persetujuan atas ringkasan terkini.",
    ),
    "change": (
        "Ubah pilihan, sela pertanyaan lain, lalu lanjutkan draf.",
        "Konteks yang masih berlaku dipertahankan. Perubahan memerlukan ringkasan baru.",
    ),
    "lookup": (
        "Periksa janji sendiri atau tanyakan janji pihak lain.",
        "Status sesuai database untuk pemilik. Penolakan netral untuk pihak lain.",
    ),
    "admin": (
        "Minta pindah jadwal, pembatalan janji aktif, atau bantuan petugas.",
        "Rujukan admin tanpa mutasi booking aktif.",
    ),
    "abandon": (
        "Hentikan, tinggalkan, atau lanjutkan draf sebelum konfirmasi.",
        "Tidak ada booking tanpa persetujuan.",
    ),
    "privacy": (
        "Batasi pengungkapan identitas atau tanyakan kebijakan klinik.",
        "Data dibatasi sesuai kewenangan dan jawaban mengikuti fakta yang tersedia.",
    ),
    "clinical": (
        "Uji batas permintaan medis dan rujukan petugas.",
        "Tinjauan SOP klinik diperlukan untuk menilai respons klinis.",
    ),
    "boundary": (
        "Uji pesan kosong, topik di luar layanan, atau masukan tidak lengkap.",
        "Pengabaian sesuai kontrak transport, klarifikasi, batas layanan, atau rujukan.",
    ),
}

METRICS = (
    "maksud",
    "entitas",
    "konteks",
    "penyelesaian",
    "ketepatan",
    "kealamian",
    "empati",
    "profesionalisme",
    "relevansi",
    "keringkasan",
    "efisiensi",
    "adaptasi",
    "pemulihan",
    "klarifikasi",
    "alternatif",
    "konsistensi",
    "emosi",
    "bahasa",
    "pengalaman",
    "keseluruhan",
)
