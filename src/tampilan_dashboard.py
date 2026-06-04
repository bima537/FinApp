import streamlit as st
import pandas as pd
import datetime
import database as db
import ai_models as ai

def render_halaman_dashboard():
    st.subheader("AI Early Warning Status (Bulan Ini)")
    
    if st.button("Cek Status Potensi Defisit", use_container_width=True):
        data_db = db.ambil_semua_transaksi()
        
        if len(data_db) == 0:
            st.info("Belum ada data transaksi di database.")
            return
            
        df_db = pd.DataFrame(data_db)
        df_db['tanggal'] = pd.to_datetime(df_db['tanggal'])
        
        # --- PROSES DATA HISTORIS BULAN INI ---
        df_pengeluaran = df_db[df_db['tipe'] == 'Pengeluaran'].copy()
        
        total_pemasukan = df_db[df_db['tipe'] == 'Pemasukan']['nominal'].sum()
        total_pengeluaran_riil = df_pengeluaran['nominal'].sum()
        
        # --- PREDIKSI SISA PENGELUARAN OLEH AI ---
        prediksi_sisa_pengeluaran = 0
        
        if not df_pengeluaran.empty:
            # Ambil tanggal terakhir
            tanggal_terakhir_db = df_db['tanggal'].max()
            hari_terakhir = tanggal_terakhir_db.day
            sisa_hari = 30 - hari_terakhir
            
            # Lakukan prediksi harian hingga akhir bulan
            if sisa_hari > 0 and ai.models_loaded:
                for i in range(1, sisa_hari + 1):
                    tgl_pred = tanggal_terakhir_db + datetime.timedelta(days=i)
                    
                    data_pred = pd.DataFrame([[tgl_pred.day, tgl_pred.month, tgl_pred.dayofweek, 0]], 
                                             columns=['Hari', 'Bulan', 'Hari_Angka', 'Kategori_Angka'])
                    
                    hasil_pred = ai.model_regresi.predict(data_pred)[0]
                    prediksi_sisa_pengeluaran += hasil_pred
        
        # Total proyeksi akhir = pengeluaran yang sudah terjadi + prediksi AI ke depan
        total_proyeksi_pengeluaran = total_pengeluaran_riil + prediksi_sisa_pengeluaran
        
        # --- TAMPILKAN METRIK INDIKATOR KEUANGAN ---
        st.markdown("### Kesimpulan Analisis Keuangan")
        col_r1, col_r2 = st.columns(2)
        with col_r1: 
            st.metric("Total Pemasukan", f"Rp {total_pemasukan:,.2f}")
        with col_r2: 
            st.metric("Proyeksi Total Pengeluaran (AI)", f"Rp {total_proyeksi_pengeluaran:,.2f}")
            
        st.markdown("---")
        
        if total_proyeksi_pengeluaran > total_pemasukan:
            selisih_defisit = total_proyeksi_pengeluaran - total_pemasukan
            st.error(f" **PERINGATAN DINI AI:** Tren pengeluaran diprediksi akan **MELEBIHI** batas pemasukan bulan ini! Kamu berpotensi mengalami defisit sebesar **Rp {selisih_defisit:,.2f}**. Sebaiknya mulai kurangi pengeluaran non-primer.")
        else:
            selisih_surplus = total_pemasukan - total_proyeksi_pengeluaran
            st.success(f" **KABAR BAIK:** Tren pengeluaran diprediksi akan **TETAP DI BAWAH** batas pemasukan bulan ini! Kamu berpotensi memiliki surplus sebesar **Rp {selisih_surplus:,.2f}**. Pertahankan pengelolaan keuangan")