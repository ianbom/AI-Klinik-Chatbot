import re
from datetime import date,datetime,timedelta
from ..core.config import WIB

FIELDS={"nik":"NIK","name":"Nama lengkap","birth_date":"Tanggal lahir","gender":"Jenis kelamin","address":"Alamat"}
KEYS={"nik":"nik","nama":"name","nama lengkap":"name","tanggal lahir":"birth_date","tgl lahir":"birth_date","ttl":"birth_date","jenis kelamin":"gender","kelamin":"gender","jk":"gender","alamat":"address"}
MONTHS="januari februari maret april mei juni juli agustus september oktober november desember".split()
DAYS="senin selasa rabu kamis jumat sabtu minggu".split()
PERSONAL=re.compile(r"\b(nik|nama(?: lengkap)?|tanggal lahir|tgl lahir|ttl|jenis kelamin|kelamin|jk|alamat)\s*[:=\-]\s*",re.I)
CODE=re.compile(r"\bBK-[A-Z0-9]{4,24}\b",re.I)
MEDICAL=re.compile(r"\b(diagnos\w*|obat\w*|gejala|dosis|penyakit apa|resep|terapi|demam|sakit|nyeri|hasil lab|pusing|batuk|mual|sesak|darah tinggi)\b",re.I)

def today():return datetime.now(WIB).date()

def calendar(text,birth=False):
 s=text.lower().replace("jum'at","jumat")
 now=today()
 if not birth:
  if "lusa" in s:return now+timedelta(days=2)
  if "besok" in s or "bsk" in s:return now+timedelta(days=1)
  if "hari ini" in s or "sekarang" in s:return now
 try:
  m=re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b",s)
  if m:return date(*map(int,m.groups()))
  m=re.search(r"\b(\d{1,2})[/-](\d{1,2})(?:[/-](\d{4}))?\b",s)
  if m:d,mo,y=m.groups()
  else:
   m=re.search(r"\b(\d{1,2})\s+("+"|".join(MONTHS)+r")(?:\s+(\d{4}))?\b",s)
   if m:d,mo,y=m.groups();mo=MONTHS.index(mo)+1
   elif not birth:
    n=re.search(r"(?:tanggal|tgl)\s*(\d{1,2})\b",s)
    if n:
     day=now.replace(day=int(n[1]))
     if day<now:day=(now.replace(day=28)+timedelta(days=4)).replace(day=int(n[1]))
     return day
    for i,name in enumerate(DAYS):
     if re.search(r"\b"+name+r"\b",s):
      delta=(i-now.weekday())%7
      return now+timedelta(days=delta or (7 if "depan" in s else 0))
    return None
   else:return None
  if birth and not y:return None
  day=date(int(y or now.year),int(mo),int(d))
  if not birth and not y and day<now:day=day.replace(year=day.year+1)
  return day
 except ValueError:return None

def clock(s):
 m=re.search(r"(?:\b(?:jam|pukul|pk)\s*|\b(?=\d{1,2}[:.]\d\d\b))(\d{1,2})(?:[.:](\d\d))?\b(?:\s*(pagi|siang|sore|malam))?",s.lower())
 if not m:return None
 hour=int(m[1])
 if hour<12 and m[3] in ("siang","sore","malam"):hour+=12
 return f"{hour:02}:{m[2] or '00'}"

def extract(text,expected=None):
 matches=list(PERSONAL.finditer(text))
 values={}
 for i,m in enumerate(matches):
  value=text[m.end():matches[i+1].start() if i+1<len(matches) else None].strip(" ,;\n\r")
  if value:values[KEYS[m[1].lower()]]=value
 if not matches:
  lines=[x.strip() for x in text.splitlines() if x.strip()]
  if len(lines)==5 and lines[0].isdigit():values=dict(zip(FIELDS,lines,strict=True))
  elif expected:values[expected]=text.strip()
  elif re.fullmatch(r"[0-9]{16}",text):values["nik"]=text
 valid={}
 for k,v in values.items():
  if k=="nik" and not re.fullmatch("[0-9]{16}",v):continue
  if k=="gender":
   v={"l":"Laki-laki","laki laki":"Laki-laki","pria":"Laki-laki","laki-laki":"Laki-laki","p":"Perempuan","wanita":"Perempuan","perempuan":"Perempuan"}.get(v.lower())
   if not v:continue
  if k=="birth_date":
   dt=calendar(v,True)
   if not dt or dt>today():continue
   v=dt.isoformat()
  if k=="name" and (not re.search(r"[^\W\d_]",v) or re.search(r"\d",v)):continue
  if len(v)>(2000 if k=="address" else 140):continue
  valid[k]=v
 return valid

def match_doctors(text,doctors):
 tokens=set(re.findall(r"[^\W\d_]+",text.lower()))
 named=[doc for doc in doctors if any(w in tokens for w in re.findall(r"\w+",doc.name.lower()) if len(w)>2 and w not in {"drg","dkk"})]
 if named:return named
 return [doc for doc in doctors if doc.specialty.lower() in text.lower()]

# Hanya kata administratif yang boleh keluar dari layanan klinik.
WORDS=set(("halo hai selamat siang malam pagi sore salam permisi tolong mau ingin boleh bisa cari ada tersedia kapan siapa saja layanan profil praktek praktik spesialis dokter dr drg jadwal kosong terdekat jam pukul besok bsk lusa hari ini berikutnya minggu depan pilih ambil pesan daftar booking reservasi buat temu periksa kontrol konsultasi klinik buka tutup lokasi dimana info informasi telepon kontak nomor alamat biaya tarif harga berapa pasien cek kode order status saya untuk yang tadi dan dengan di ke dari jadwalkan detail tentang apakah namanya dokter gigi poli anak umum mata penyakit dalam jantung kulit kelamin kandungan saraf ganti batal ubah pindah reschedule terima kasih "+ " ".join(DAYS)).split())
def sanitize(text,doctors):
 if PERSONAL.search(text) or CODE.search(text) or re.search(r"\d{5}|@|https?://",text):return ""
 allowed=WORDS|{w for d in doctors for w in re.findall(r"[a-z]+",d.specialty.lower())}
 return " ".join(w for w in re.findall(r"[a-z]+",text.lower()) if w in allowed)[:300]
