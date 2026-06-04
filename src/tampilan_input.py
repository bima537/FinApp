# src/tampilan_input.py
import streamlit as st
import datetime
import pandas as pd
import database as db
import ai_models as ai

@st.dialog("📝 Edit Transaksi")
def form_edit_dialog(row_data):
    st.write(f"Mengubah data ID: {row_data['id']}")
    
    tanggal_edit = st.date_input("Tanggal", datetime.datetime.strptime(row_data['tanggal'], "%Y-%m-%d").date())
    tipe_edit = st.selectbox("Tipe Transaksi", ["Pengeluaran", "Pemasukan"], index=0 if row_data['tipe'] == "Pengeluaran" else 1)
    nominal_edit = st.number_input("Nominal (Rp)", min_value=0, value=int(row_data['nominal']), step=1000)
    deskripsi_edit = st.text_input("Deskripsi Transaksi", value=row_data['deskripsi'])
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Batal", use_container_width=True):
            st.rerun()
    with col2:
        if st.button("Simpan Perubahan", type="primary", use_container_width=True):
            if deskripsi_edit and nominal_edit > 0:
                if tipe_edit == "Pengeluaran" and deskripsi_edit != row_data['deskripsi']:
                    kategori_edit = ai.prediksi_kategori_nlp(deskripsi_edit)
                elif tipe_edit == "Pemasukan":
                    kategori_edit = "Pemasukan"
                else:
                    kategori_edit = row_data['kategori']
                
                data_update = {
                    "tanggal": str(tanggal_edit),
                    "tipe": tipe_edit,
                    "nominal": nominal_edit,
                    "deskripsi": deskripsi_edit,
                    "kategori": kategori_edit
                }
                
                try:
                    db.update_transaksi(row_data['id'], data_update)
                    st.success("Data berhasil diperbarui!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Gagal mengupdate: {e}")

def render_halaman_input():
    st.title("Manajemen Tabel Transaksi (CRUD)")
    
    tab_tambah, tab_kelola = st.tabs([" Tambah Transaksi Baru", "⚙️ Kelola & Lihat Transaksi"])
    
    # TAB: CREATE (TAMBAH DATA)
    with tab_tambah:
        st.subheader("📝 Catat Transaksi Baru")
        
        col1, col2 = st.columns(2)
        with col1:
            tanggal_input = st.date_input("Tanggal", datetime.date.today(), key="add_tgl")
            tipe_input = st.selectbox("Tipe Transaksi", ["Pengeluaran", "Pemasukan"], key="add_tipe")
        with col2:
            nominal_input = st.number_input("Nominal (Rp)", min_value=0, step=1000, key="add_nom")
            deskripsi_input = st.text_input("Deskripsi Transaksi", placeholder="Contoh: bayar bemo, jajan sore", key="add_desk")

        if st.button("Simpan ke Supabase", type="primary", use_container_width=True):
            if deskripsi_input and nominal_input > 0:
                if tipe_input == "Pengeluaran":
                    kategori_terpilih = ai.prediksi_kategori_nlp(deskripsi_input)
                else:
                    kategori_terpilih = "Pemasukan"
                    
                data_transaksi = {
                    "tanggal": str(tanggal_input),
                    "deskripsi": deskripsi_input,
                    "nominal": nominal_input,
                    "tipe": tipe_input,
                    "kategori": kategori_terpilih
                }
                
                try:
                    db.simpan_transaksi(data_transaksi)
                    st.success(f"Berhasil disimpan! Kategori otomatis (AI): **{kategori_terpilih}**")
                except Exception as e:
                    st.error(f"Gagal menyimpan ke database: {e}")
            else:
                st.warning("Mohon isi deskripsi dan nominal transaksi dengan benar!")

    # TAB: READ, UPDATE, DELETE
    with tab_kelola:
        st.subheader("📊 Daftar Transaksi yang Tersimpan")
        
        # READ: Ambil data dari database
        data_raw = db.ambil_semua_transaksi()
        
        if len(data_raw) == 0:
            st.info("Belum ada data transaksi di database.")
            return
            
        df = pd.DataFrame(data_raw)
        
        df = df.sort_values('id', ascending=True).reset_index(drop=True)
        
        st.markdown("""
        <style>
        .table-header { font-weight: bold; border-bottom: 2px solid #ccc; padding: 5px 0; }
        </style>
        """, unsafe_allow_html=True)
        
        # Header Tabel
        h_col1, h_col2, h_col3, h_col4, h_col5, h_col6 = st.columns([1, 2, 3, 2, 2, 2])
        h_col1.markdown("**ID**")
        h_col2.markdown("**Tanggal**")
        h_col3.markdown("**Deskripsi**")
        h_col4.markdown("**Nominal**")
        h_col5.markdown("**Kategori**")
        h_col6.markdown("**Aksi**")
        st.markdown("---")
        
        # Isi Tabel + Tombol Aksi
        for index, row in df.iterrows():
            col_id, col_tgl, col_desk, col_nom, col_kat, col_aksi = st.columns([1, 2, 3, 2, 2, 2])
            
            col_id.write(str(row['id']))
            col_tgl.write(str(row['tanggal']))
            col_desk.write(row['deskripsi'])
            
            # Beri warna pembeda untuk Pemasukan vs Pengeluaran
            if row['tipe'] == "Pemasukan":
                col_nom.write(f":green[Rp {row['nominal']:,}]")
            else:
                col_nom.write(f":red[Rp {row['nominal']:,}]")
                
            col_kat.write(f"`{row['kategori']}`")
            
            btn_edit_col, btn_del_col = col_aksi.columns(2)
            
            # UPDATE
            if btn_edit_col.button("✏️", key=f"edit_{row['id']}", help="Ubah data ini"):
                form_edit_dialog(row)
                
            # DELETE
            if btn_del_col.button("🗑️", key=f"del_{row['id']}", help="Hapus data ini"):
                try:
                    db.hapus_transaksi(row['id'])
                    st.toast(f"Data ID {row['id']} berhasil dihapus!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Gagal menghapus: {e}")