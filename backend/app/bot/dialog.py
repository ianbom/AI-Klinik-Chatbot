import json
import re
from datetime import date,timedelta
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from ..core.security import cipher
from ..models import Draft,Booking,Patient,Doctor
from ..schemas import PatientInput,Choice
from ..services.clinic import available,create_confirmed,notify,required,reserve,view,visits
from .parse import CODE,FIELDS,PERSONAL,calendar,clock,extract,match_doctors,today

HELP="Saya bisa membantu mencari dokter, melihat jadwal, membuat booking, atau mengecek kode booking."
FORM="Kirim sekaligus atau isi satu per satu:\n"+"\n".join(f"{label}: " for label in FIELDS.values())
ADMIN="Silakan hubungi admin klinik untuk verifikasi lebih lanjut."
STATUS={"confirmed":"Terkonfirmasi","completed":"Selesai","cancelled":"Dibatalkan","no_show":"Tidak hadir"}
YES={"ya","iya","setuju","konfirmasi","ya konfirmasi","ya, konfirmasi","benar","1","ok","oke"}
ACTIVE=Draft.step.not_in(("confirmed","cancelled"))

async def current(db,cid):
 return await db.scalar(select(Draft).where(Draft.conversation_id==cid,ACTIVE))

async def owner(db,cid,code,patient=None):
 query=visits().where(Draft.conversation_id==cid,Booking.code==code.upper())
 if patient:query=query.where(Booking.patient_id==patient.id)
 return (await db.execute(query)).first()

def listing(values):
 return "\n".join(f"{i}. {v}" for i,v in enumerate(values,1))

def pick(values,s):
 return values[int(s)-1] if s.isdigit() and len(s)<4 and 1<=int(s)<=len(values) else None

def diff(patient,fields):
 return [k for k in ("name","birth_date","gender") if getattr(patient,k).strip().casefold()!=fields[k].strip().casefold()]

class Dialog:
 def __init__(self,db,draft,doctors,settings):
  self.db=db
  self.draft=draft
  self.cid=draft.conversation_id
  self.doctors=doctors
  self.settings=settings
  self.state=json.loads(cipher.decrypt(draft.payload_cipher))
  self.fields=self.state.setdefault("fields",{})

 def reply(self,text,step=None,private=False):
  if step:self.draft.step=step
  self.draft.payload_cipher=cipher.encrypt(json.dumps(self.state).encode())
  notify(self.db,None,self.cid,text,"[Ringkasan atau verifikasi identitas disamarkan]" if private else None)

 def invalidate(self):
  self.draft.revision+=1
  self.draft.approved_revision=None
  self.state.pop("review",None)

 def doctor(self):
  return next((d for d in self.doctors if str(d.id)==self.state.get("doctor")),None)

 def choose(self,d):
  self.state["doctor"]=str(d.id)
  self.state.pop("choices",None)
  self.invalidate()

 def list_doctors(self,docs):
  self.state["choices"]=[str(d.id) for d in docs]
  self.reply("Pilih dokter dengan nomor atau nama:\n"+listing([f"{d.name} · {d.specialty}" for d in docs]),"doctor")

 async def dates(self,doc):
  days=[]
  for n in range(15):
   day=today()+timedelta(days=n)
   if await available(self.db,doc,day):days.append(day.isoformat())
  self.state["dates"]=days
  if not days:return self.reply(f"Belum ada slot {doc.name} hingga 14 hari ke depan. Pilih dokter lain.","doctor")
  self.reply(f"Jadwal {doc.name} (WIB). Pilih nomor atau tanggal:\n"+listing([date.fromisoformat(d).strftime("%d/%m/%Y") for d in days]),"date")

 async def schedule(self,s):
  if not self.doctors:return self.reply("Belum ada dokter aktif. "+ADMIN)
  st=self.state
  step=self.draft.step
  chosen=pick(st.get("choices",[]),s) if step=="doctor" else None
  matches=match_doctors(s,self.doctors)
  when=calendar(s)
  if step=="date" and not when:
   selected=pick(st.get("dates",[]),s)
   if selected:when=date.fromisoformat(selected)
  hour=clock(s)
  if step=="hour" and not hour:
   hour=pick(st.get("slots",[]),s)
   if not hour and s.isdigit() and len(s)<=2:hour=clock("jam "+s)
  if re.search(r"\d{1,2}[/-]\d{1,2}|(?:tgl|tanggal)\s+\d",s) and not when:
   return self.reply("Tanggal tidak valid. Gunakan format DD/MM/YYYY.")
  if when and not today()<=when<=today()+timedelta(days=14):
   st.pop("day",None);st.pop("hour",None);self.invalidate()
   return self.reply("Pilih tanggal mulai hari ini hingga 14 hari ke depan (WIB).","date")
  if chosen:matches=[d for d in self.doctors if str(d.id)==chosen]
  if matches:
   st.pop("hour",None)
   if len(matches)==1:self.choose(matches[0])
   else:st.pop("doctor",None)
  if when:
   st["day"]=str(when);st.pop("hour",None)
  if hour:st["hour"]=hour
  self.invalidate()
  doc=self.doctor()
  if not doc:
   docs=matches or self.doctors
   if when:
    docs=[d for d in docs if await available(self.db,d,when)]
    if not docs:return self.reply("Tidak ada dokter tersedia pada tanggal tersebut. Pilih tanggal lain.","date")
   return self.list_doctors(docs)
  if "day" not in st or date.fromisoformat(st["day"])<today():
   st.pop("day",None)
   return await self.dates(doc)
  day=date.fromisoformat(st["day"])
  slots=await available(self.db,doc,day)
  st["slots"]=slots
  if not slots:
   st.pop("day",None);st.pop("hour",None)
   return await self.dates(doc)
  if st.get("hour") not in slots:
   prefix="Jam tersebut tidak tersedia. " if st.pop("hour",None) else ""
   return self.reply(prefix+f"{doc.name} · {day:%d/%m/%Y} WIB\n"+listing(slots)+"\nPilih nomor atau sebutkan jam.","hour")
  return await self.identity("")

 async def identity(self,raw):
  st=self.state
  step=self.draft.step
  if raw:
   expected=next((k for k in FIELDS if k not in self.fields),None)
   values=extract(raw,expected)
   self.invalidate()
   if values:
    st.pop("verified",None)
    st.pop("resolved",None)
    self.fields.update(values)
  missing=[v for k,v in FIELDS.items() if k not in self.fields]
  if missing:
   if not raw and not self.fields:return self.reply(FORM,"identity")
   return self.reply("Mohon lengkapi atau perbaiki: "+", ".join(missing)+".\nKirim "+missing[0]+" terlebih dahulu.","identity")
  patient=await self.patient()
  st["patient_version"]=patient.version if patient else None
  if patient and diff(patient,self.fields) and st.get("resolved")!=patient.version:
   if st.get("verified")!=patient.version:
    return self.reply("Untuk verifikasi, kirim kode booking lama pasien dari nomor ini. Jika tidak ada, hubungi admin klinik.","verify")
   return self.correction(patient)
  return self.review()

 async def patient(self,lock=False):
  q=select(Patient).where(Patient.nik==self.fields["nik"])
  return await self.db.scalar(q.with_for_update().execution_options(populate_existing=True) if lock else q)

 async def verify(self,s):
  match=CODE.search(s)
  patient=await self.patient()
  if patient and match and await owner(self.db,self.cid,match[0],patient):
   self.state["verified"]=patient.version
   return self.correction(patient)
  self.state["attempts"]=self.state.get("attempts",0)+1
  if self.state["attempts"]>=3:
   self.state["locked"]=True
   return self.reply("Verifikasi tidak berhasil. "+ADMIN,"blocked")
  self.reply("Kode tidak cocok. Periksa kembali kode booking lama atau hubungi admin klinik.")

 def correction(self,patient):
  pending=self.state.setdefault("corrections",diff(patient,self.fields))
  if not pending:
   self.state["resolved"]=patient.version
   self.state.pop("corrections",None)
   return self.review()
  field=pending[0]
  self.reply(f"{FIELDS[field]} berbeda. Mana yang benar?\n1. Data lama: {getattr(patient,field)}\n2. Data baru: {self.fields[field]}\nPerubahan disimpan setelah konfirmasi booking.","correct",True)

 async def correct(self,s):
  p=await self.patient()
  if not p or p.version!=self.state.get("verified"):
   self.state.pop("corrections",None)
   return await self.identity("")
  if s not in {"1","2","lama","baru"}:return self.reply("Pilih 1 untuk data lama atau 2 untuk data baru.")
  key=self.state["corrections"].pop(0)
  if s in {"1","lama"}:self.fields[key]=getattr(p,key)
  self.invalidate()
  self.correction(p)

 def review(self):
  st=self.state
  doc=self.doctor()
  if not doc or not st.get("hour"):return self.list_doctors(self.doctors)
  st["review"]=self.draft.revision
  p=self.fields
  self.reply(f"Konfirmasi booking\n{doc.name} · {doc.specialty}\n{st['day']} · {st['hour']} WIB (60 menit)\n{p['name']} · NIK ••••{p['nik'][-4:]}\n{p['birth_date']} · {p['gender']}\n\n1. Ya, konfirmasi\n2. Perbaiki data\n3. Ganti jadwal\n4. Batalkan proses","review",True)

 async def confirm(self):
  st=self.state
  if self.draft.revision!=st.get("review"):return self.review()
  doc=self.doctor()
  if not doc:return self.list_doctors(self.doctors)
  choice=Choice(doctor=doc.id,day=st["day"],hour=st["hour"])
  try:
   async with self.db.begin_nested():
    doctor=await required(self.db,Doctor,doc.id,True)
    slot=await reserve(self.db,doctor,choice)
    patient=await self.patient(True)
    if (patient.version if patient else None)!=st["patient_version"]:
     self.invalidate()
     return await self.identity("")
    if patient:
     changes=diff(patient,self.fields)
     if changes and st.get("resolved")!=patient.version:return await self.identity("")
     for key in changes:setattr(patient,key,self.fields[key])
     if changes:patient.version+=1
    else:
     patient=Patient(**PatientInput(**self.fields).model_dump())
     self.db.add(patient)
    self.draft.step="confirmed"
    self.draft.approved_revision=self.draft.revision
    self.draft.slot_id=slot.id
    self.draft.payload_cipher=cipher.encrypt(json.dumps(st).encode())
    await self.db.flush()
    await create_confirmed(self.db,self.draft,patient,slot,doctor,choice)
  except (HTTPException,IntegrityError):
   await self.db.refresh(self.draft)
   st.pop("hour",None)
   self.invalidate()
   if await self.patient() and st.get("patient_version") is None:return await self.identity("")
   return await self.schedule("")

 async def handle(self,raw,intent):
  s=raw.casefold().strip().rstrip(".!?")
  step=self.draft.step
  st=self.state
  if intent=="media":return self.reply("Mohon kirim pesan teks. Lampiran tidak diproses.")
  if intent=="medical":return self.reply("Saya hanya melayani administrasi. Silakan konsultasikan keluhan dengan dokter.")
  if intent=="change":return self.reply("Pembatalan atau perubahan booking yang sudah dikonfirmasi hanya dapat dilakukan admin klinik.")
  if intent=="cancel":
   self.invalidate()
   return self.reply("Proses dibatalkan. Booking yang telah dikonfirmasi tidak berubah.","cancelled")
  if intent=="restart":
   st.clear();self.invalidate()
   return self.reply(self.settings.greeting+"\n"+HELP,"cancelled")
  if intent=="clinic":return self.reply(self.settings.greeting+"\n"+self.settings.info+"\n"+HELP)
  if intent=="verify":return await self.verify(s)
  if intent=="lookup":
   code=CODE.search(raw)
   if not code:return self.reply("Silakan kirim kode booking, misalnya BK-XXXXXXXXXX.")
   row=await owner(self.db,self.cid,code[0])
   if not row:return self.reply("Booking tidak ditemukan.")
   b=view(row)
   suffix="\nJadwal berubah. Tunggu konfirmasi admin klinik." if b["affected"] else ""
   return self.reply(f"{b['code']} · {STATUS[b['status']]}\n{b['doctor_name']}\n{b['day']} · {b['hour']} WIB"+suffix)
  if intent=="doctors":
   if not self.doctors:return self.reply("Belum ada dokter aktif.")
   if step in {"start","doctor"}:return self.list_doctors(self.doctors)
   return self.reply(listing([f"{d.name} · {d.specialty}" for d in self.doctors])+"\nPilihan Anda tetap tersimpan.")
  if intent=="profile":
   docs=match_doctors(s,self.doctors) or ([self.doctor()] if self.doctor() else [])
   if not docs:return self.reply("Sebutkan nama dokter atau spesialisasinya.")
   if len(docs)==1 and step in {"start","doctor"}:self.choose(docs[0])
   return self.reply("\n".join(f"{d.name} · {d.specialty}\n{d.profile}" for d in docs)+"\nKetik jadwal untuk melihat jam praktik.")
  if intent=="back":
   self.invalidate()
   if step=="doctor":return self.reply(HELP,"start")
   if step in {"hour","date"}:st.pop("day",None)
   if step=="date":st.pop("doctor",None)
   st.pop("hour",None)
   return await self.schedule("")
  if intent=="correct":return await self.correct(s)
  if intent=="edit":
   self.invalidate()
   for key in ("verified","resolved","corrections","fields"):st.pop(key,None)
   return self.reply(FORM,"identity")
  if intent=="identity":return await self.identity(raw)
  if intent=="confirm":return await self.confirm()
  if intent=="schedule":
   if step in {"identity","review","verify","correct"} and s in ("3","ganti jadwal"):
    st.pop("day",None);st.pop("hour",None)
    return await self.schedule("")
   return await self.schedule(s)
  if step=="review":return self.reply("Pilih 1 untuk konfirmasi, 2 untuk koreksi, 3 untuk mengganti jadwal atau 4 untuk batal.")
  self.reply(HELP)
