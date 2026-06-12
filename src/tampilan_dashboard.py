import streamlit as st
import datetime
import pandas as pd
import calendar
import database as db
import ai_models as ai

def render_halaman_dashboard():
    st.subheader("🔮 AI Financial Early Warning System")
    st.write("Sistem ini menganalisis riwayat transaksi bulan lalu dan performa bulan berjalan menggunakan model Machine Learning XGBoost.")
    
    if st.button("Cek Status Potensi Defisit", use_container_width=True):
        # 1. READ: Ambil seluruh data dari database
        data_db = db.ambil_semua_transaksi()
        
        if len(data_db) == 0:
            st.info("Belum ada data transaksi di database.")
            return
            
        df_db = pd.DataFrame(data_db)
        df_db.columns = df_db.columns.str.lower()
        df_db['tanggal'] = pd.to_datetime(df_db['tanggal'])
        
        # 2. DEFINISIKAN PARAMETER WAKTU
        hari_ini = datetime.date.today()
        tahun_ini = hari_ini.year
        bulan_ini = hari_ini.month
        
        # Hitung parameter bulan lalu (t-1)
        if bulan_ini == 1:
            bulan_lalu = 12
            tahun_lalu = tahun_ini - 1
        else:
            bulan_lalu = bulan_ini - 1
            tahun_lalu = tahun_ini
            
        _, total_hari_bulan_ini = calendar.monthrange(tahun_ini, bulan_ini)
        sisa_hari = total_hari_bulan_ini - hari_ini.day
        
        # 3. FILTERING DATA BULAN BERJALAN (t)
        df_bulan_ini = df_db[
            (df_db['tanggal'].dt.month == bulan_ini) & 
            (df_db['tanggal'].dt.year == tahun_ini)
        ].copy()
        
        pemasukan_ini = df_bulan_ini[df_bulan_ini['tipe'] == 'Pemasukan']['nominal'].sum()
        pengeluaran_ini = df_bulan_ini[df_bulan_ini['tipe'] == 'Pengeluaran']['nominal'].sum()
        sisa_saldo_sekarang = pemasukan_ini - pengeluaran_ini
        
        # 4. FILTERING DATA BULAN LALU (t-1) UNTUK FITUR MODEL
        df_bulan_lalu = df_db[
            (df_db['tanggal'].dt.month == bulan_lalu) & 
            (df_db['tanggal'].dt.year == tahun_lalu)
        ].copy()
        
        pemasukan_lalu = df_bulan_lalu[df_bulan_lalu['tipe'] == 'Pemasukan']['nominal'].sum()
        pengeluaran_lalu = df_bulan_lalu[df_bulan_lalu['tipe'] == 'Pengeluaran']['nominal'].sum()
        
        # Ekstrak detail kategori pengeluaran bulan lalu (t-1)
        df_pengeluaran_lalu = df_bulan_lalu[df_bulan_lalu['tipe'] == 'Pengeluaran']
        
        # Mapping nominal ke variabel kategori (samakan dengan sebutan di database kamu)
        gaya_hidup = df_pengeluaran_lalu[df_pengeluaran_lalu['kategori'].str.lower() == 'gaya hidup']['nominal'].sum()
        kebutuhan_harian = df_pengeluaran_lalu[df_pengeluaran_lalu['kategori'].str.lower() == 'kebutuhan harian']['nominal'].sum()
        transportasi = df_pengeluaran_lalu[df_pengeluaran_lalu['kategori'].str.lower() == 'transportasi']['nominal'].sum()
        tagihan = df_pengeluaran_lalu[df_pengeluaran_lalu['kategori'].str.lower() == 'tagihan']['nominal'].sum()
        pendidikan = df_pengeluaran_lalu[df_pengeluaran_lalu['kategori'].str.lower() == 'pendidikan']['nominal'].sum()
        
        # Bungkus ke dalam dictionary format input ai_models
        detail_kategori_lalu = {
            'Gaya Hidup': gaya_hidup,
            'Kebutuhan Harian': kebutuhan_harian,
            'Transportasi': transportasi,
            'Tagihan': tagihan,
            'Pendidikan': pendidikan
        }
        
        # 5. JALANKAN PREDIKSI MACHINE LEARNING VIA AI_MODELS
        # Mengembalikan nilai probabilitas persen (0% - 100%)
        try:
            risiko_pct = ai.prediksi_risiko_defisit(
                pemasukan_ini=pemasukan_ini,
                pemasukan_lalu=pemasukan_lalu,
                pengeluaran_lalu=pengeluaran_lalu,
                detail_kategori_lalu=detail_kategori_lalu,
                pengeluaran_ini_berjalan=pengeluaran_ini
            )
        except Exception as e:
            st.error(f"Gagal melakukan kalkulasi prediksi model AI: {e}")
            return

        # 6. TAMPILKAN METRIK UTAMA DASHBOARD
        st.markdown("### 📊 Ringkasan Finansial Bulan Ini")
        col_r1, col_r2, col_r3 = st.columns(3)
        with col_r1: 
            st.metric("Total Pemasukan", f"Rp {pemasukan_ini:,.0f}")
        with col_r2: 
            st.metric("Total Pengeluaran", f"Rp {pengeluaran_ini:,.0f}")
        with col_r3: 
            st.metric("Sisa Saldo Saat Ini", f"Rp {sisa_saldo_sekarang:,.0f}")
            
        st.markdown("---")
        
        # 7. LOGIKA PENENTUAN STATUS BERBASIS AMBANG BATAS PROBABILITAS
        st.markdown("### 👁️ Hasil Analisis Diagnostik AI")
        
        if risiko_pct < 45.0:
            st.success(f"### 🎉 KONDISI AMAN (Tingkat Risiko: {risiko_pct:.1f}%)")
            st.balloons()
            st.markdown(
                "> **Analisis Sistem:** Berdasarkan tren pemasukan berjalan dan profil belanja kamu di bulan lalu, "
                "model memprediksi sirkulasi keuangan kamu masih berada di zona aman. Pertahankan kedisiplinan finansial ini!"
            )
        else:
            # Cari kategori dengan pengeluaran terbesar di bulan lalu untuk dijadikan insight
            # Default penanganan jika data bulan lalu kosong
            if pengeluaran_lalu > 0:
                kategori_terboros = max(detail_kategori_lalu, key=detail_kategori_lalu.get)
                nominal_terboros = detail_kategori_lalu[kategori_terboros]
                persentase_terboros = (nominal_terboros / pengeluaran_lalu) * 100
            else:
                kategori_terboros = "Belum terdeteksi"
                nominal_terboros = 0
                persentase_terboros = 0

            if risiko_pct < 65.0:
                st.warning(f"### ⚠️ STATUS WASPADA (Tingkat Risiko: {risiko_pct:.1f}%)")
                st.markdown(
                    "> **Analisis Sistem:** Perhatian! Model mendeteksi adanya indikasi pergeseran finansial yang kurang stabil. "
                    "Beberapa pos pengeluaran sekunder dari riwayat transaksi perlu segera dikendalikan agar tidak membengkak."
                )
            else:
                st.error(f"### 🚨 PERINGATAN BAHAYA DEFISIT (Tingkat Risiko: {risiko_pct:.1f}%)")
                st.markdown(
                    "> **Analisis Sistem:** Model mendeteksi tingkat kerawanan defisit yang sangat tinggi sebelum bulan berakhir. "
                    "Keseimbangan kas terancam jebol karena rasio belanja tidak sebanding dengan ketersediaan dana masuk aktif."
                )
            
            # 8. ENGINE ADVISOR: MEMBERITAHUKAN APA YANG PERLU DIHEMAT
            st.markdown("#### 💡 Rekomendasi Penghematan Prioritas:")
            
            if kategori_terboros == 'Gaya Hidup' and nominal_terboros > 0:
                st.info(
                    f"**Prioritas Utama:** Batasi alokasi pada pos **Gaya Hidup (Nongkrong/Game)**. Bulan lalu kategori ini menyerap "
                    f"**{persentase_terboros:.1f}%** anggaranmu (Rp {nominal_terboros:,.0f}). "
                    f"Kurangi frekuensi hangout malam atau tunda dulu top-up voucher game demi mengamankan sisa bulan berjalan."
                )
            elif kategori_terboros == 'Kebutuhan Harian' and persentase_terboros > 50:
                st.info(
                    f"**Prioritas Utama:** Evaluasi operasional pos **Kebutuhan Harian** (Rp {nominal_terboros:,.0f}). "
                    f"Angka ini menguras **{persentase_terboros:.1f}%** tabunganmu. "
                    f"Siasati dengan mencari alternatif tempat makan/warung yang menyediakan porsi ekonomis atau mulailah menanak nasi sendiri di kos."
                )
            elif kategori_terboros == 'Tagihan':
                st.info(
                    f"**Prioritas Utama:** Cari alternatif efisiensi pada pos **Tagihan (Kos/Pulsa/Internet)** (Rp {nominal_terboros:,.0f}). "
                    f"Pengeluaran ini memakan porsi **{persentase_terboros:.1f}%**. "
                    f"Manfaatkan ketersediaan jaringan wifi gratis di area kampus Universitas Timor (UNIMOR) secara maksimal untuk kebutuhan tugas kuliah agar kuota datamu lebih awet."
                )
            else:
                st.info(
                    f"**Prioritas Utama:** Lakukan pemangkasan umum secara merata. Jejak transaksi terbesar kamu mengarah ke pos "
                    f"**{kategori_terboros}** sebesar **{persentase_terboros:.1f}%**. "
                    f"Perketat pencatatan transaksi mikro harian agar dana cadangan tidak bocor secara terselubung."
                )
                
            # 9. INTEGRASI FITUR REKOMENDASI AMAN BELANJA HARIAN
            if sisa_hari > 0:
                batas_aman_harian = max(0, sisa_saldo_sekarang / sisa_hari)
                st.markdown(f"**📍 Guideline Batas Belanja:** Agar aman hingga akhir bulan, kuota maksimal belanja harianmu mulai besok adalah **Rp {round(batas_aman_harian, -2):,.0f} / hari**.")