from supabase import create_client, Client
import os
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def ambil_semua_transaksi():
    response = supabase.from_("transaksi").select("*").execute()
    return response.data

def simpan_transaksi(data):
    return supabase.from_("transaksi").insert(data).execute()

def update_transaksi(id_transaksi, data_update):
    response = supabase.table("transaksi").update(data_update).eq("id", id_transaksi).execute()
    return response.data

def hapus_transaksi(id_transaksi):
    response = supabase.table("transaksi").delete().eq("id", id_transaksi).execute()
    return response.data
