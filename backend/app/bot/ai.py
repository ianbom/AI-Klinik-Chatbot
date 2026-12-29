from functools import lru_cache
from langchain_core.messages import HumanMessage,SystemMessage
from langchain_core.tools import tool
from langchain_deepseek import ChatDeepSeek
from ..core.config import config

TOOLS={
 "get_clinic_information":"Salam, informasi klinik, alamat dan jam buka",
 "get_doctors":"Daftar dokter dan spesialisasi",
 "get_doctor_details":"Profil dokter tertentu",
 "get_available_dates":"Hari praktik, jadwal terdekat",
 "get_available_slots":"Jam tersedia, memilih jadwal atau memulai booking",
 "check_booking":"Pemeriksaan kode booking",
}

def definition(name,description):
 @tool(name,description=description)
 def lookup()->str:
  return name
 return lookup

tools={k:definition(k,v) for k,v in TOOLS.items()}

@lru_cache
def model():
 return ChatDeepSeek(model=config.deepseek_model,api_key=config.deepseek_api_key,
   api_base="https://api.deepseek.com",temperature=0,timeout=8,max_retries=0,
   max_tokens=120,extra_body={"thinking":{"type":"disabled"}}).bind_tools(list(tools.values()))

async def classify(safe,step):
 if not safe or not config.deepseek_api_key.get_secret_value():return ""
 try:
  reply=await model().ainvoke([SystemMessage(content="Asisten administrasi klinik. Pilih satu fungsi baca sesuai permintaan pengguna. Jika tidak jelas jawab klarifikasi. Jangan membuat data atau mengambil keputusan transaksi. Tahap saat ini: "+step),HumanMessage(content=safe)])
  if len(reply.tool_calls)==1:
   call=reply.tool_calls[0]
   if call["name"] in tools and not call["args"]:return tools[call["name"]].invoke({})
 except Exception:
  # Kegagalan provider tidak boleh membocorkan input atau menghentikan formulir.
  return ""
 return ""
