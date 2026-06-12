import streamlit as st
import joblib
import pandas as pd
import os
import re
import numpy as np
from datetime import datetime

@st.cache_resource
def load_smart_cashflow_models():
    nlp_path = os.path.join('model', 'nlp_model.pkl')
    classifier_path = os.path.join('model', 'klasifikasi_defisit_model.pkl')
    features_path = os.path.join('model', 'model_features_columns.pkl')
    
    nlp = joblib.load(nlp_path)
    classifier = joblib.load(classifier_path)
    features = joblib.load(features_path)
    return nlp, classifier, features

try:
    nlp_model, clf_model, feature_columns = load_smart_cashflow_models()
except Exception as e:
    st.error(f"Gagal memuat file pkl dari direktori 'model/'. Error: {e}")

def prediksi_finansial_nlp(deskripsi_mentah: str):
    """
    Fungsi NLP dengan intervensi Kamus Prioritas Utama untuk
    mengatasi bias/overfitting pada model biner SVM.
    """
    # 1. Preprocessing awal
    teks_clean = deskripsi_mentah.lower().strip()
    
    # Menghandle variasi penulisan duplikasi (jalan2 / jalan-jalan -> jalan jalan)
    teks_clean = re.sub(r'(\b\w+)[2²]', r'\1 \1', teks_clean)
    teks_clean = re.sub(r'[^a-zA-Z0-9\s]', ' ', teks_clean)
    
    kata_kunci = teks_clean.split()
    
    # Kategori default awal
    kategori_terprediksi = None

    # --- TAHAP 1: KAMUS UTAMA (INTERVENSI LANGSUNG) ---
    # Jika kata-kata sensitif ini terdeteksi, langsung kunci kategorinya di sini!
    if any(x in kata_kunci for x in ['pantai', 'liburan', 'wisata', 'healing', 'hotel', 'villa', 'travel', 'nonton', 'bioskop', 'konser', 'laut', 'rekreasi']):
        kategori_terprediksi = "Liburan"
    elif any(x in kata_kunci for x in ['nongkrong', 'kopi', 'cafe', 'game', 'diamond', 'baju', 'kaos', 'sepatu', 'jajan', 'topup', 'mall']):
        kategori_terprediksi = "Gaya Hidup"
    elif any(x in kata_kunci for x in ['bemo', 'bensin', 'ojek', 'grab', 'maxim', 'motor', 'mobil', 'solar', 'parkir']):
        kategori_terprediksi = "Transportasi"
    elif any(x in kata_kunci for x in ['kos', 'pulsa', 'kuota', 'wifi', 'listrik', 'air', 'tagihan', 'token']):
        kategori_terprediksi = "Tagihan"
    elif any(x in kata_kunci for x in ['print', 'buku', 'fotokopi', 'kuliah', 'ukt', 'semester', 'kampus', 'skripsi', 'tugas']):
        kategori_terprediksi = "Pendidikan"

    # --- TAHAP 2: MACHINE LEARNING FALLBACK ---
    # Jika kalimat tidak mengandung kata-kata di atas, baru serahkan ke model .pkl asli
    if kategori_terprediksi is None:
        try:
            if hasattr(nlp_model, 'steps'):
                tfidf_vectorizer = nlp_model.steps[0][1]
                svm_classifier = nlp_model.steps[1][1]
                
                X_transformed = tfidf_vectorizer.transform([teks_clean])
                scores = svm_classifier.decision_function(X_transformed)
                
                if len(scores.shape) > 1 and scores.shape[1] > 1:
                    idx_terbesar = np.argmax(scores[0])
                    kategori_terprediksi = svm_classifier.classes_[idx_terbesar]
                else:
                    idx = 1 if scores[0] > 0 else 0
                    kategori_terprediksi = svm_classifier.classes_[idx]
            else:
                kategori_terprediksi = nlp_model.predict([teks_clean])[0]
                
        except Exception as e:
            # Jaring pengaman terakhir jika model crash/error biner
            if any(x in kata_kunci for x in ['makan', 'nasi', 'salome', 'bakso', 'sayur', 'sabun', 'belanja']):
                kategori_terprediksi = "Kebutuhan Harian"
            else:
                kategori_terprediksi = "Kebutuhan Harian"

    # 3. Logika Penentuan Sifat/Prioritas Keuangan Otomatis
    if str(kategori_terprediksi).lower() in ["gaya hidup", "liburan"]:
        prioritas = "Tidak Penting"
    else:
        prioritas = "Penting"
        
    return prioritas, kategori_terprediksi

def prediksi_risiko_defisit(pemasukan_ini, pemasukan_lalu, pengeluaran_lalu, detail_kategori_lalu: dict, pengeluaran_ini_berjalan):
    # 1. Hitung proyeksi pengeluaran sampai akhir bulan secara matematis
    hari_ini = datetime.now().day
    if hari_ini == 0: hari_ini = 1
    
    # Estimasi total pengeluaran jika polanya konstan sampai tanggal 30
    proyeksi_pengeluaran_ini = (pengeluaran_ini_berjalan / hari_ini) * 30
    
    # 2. Masukkan ke rumus rasio XGBoost kamu
    pemasukan_vs_lalu = pemasukan_ini / (pemasukan_lalu + 1)
    
    # Gunakan proyeksi pengeluaran sebagai pendekatan lag window
    avg_pengeluaran_2bln = (pengeluaran_lalu + proyeksi_pengeluaran_ini) / 2
    
    # Bungkus data sesuai dengan nama kolom yang dikenali model saat training (lowercase & snake_case)
    input_data = {
        'Pemasukan': pemasukan_ini,
        'pemasukan_bulan_lalu': pemasukan_lalu,
        'pengeluaran_bulan_lalu': pengeluaran_lalu,
        'gaya_hidup_bulan_lalu': detail_kategori_lalu.get('Gaya Hidup', 0),
        'kebutuhan_harian_bulan_lalu': detail_kategori_lalu.get('Kebutuhan Harian', 0),
        'transportasi_bulan_lalu': detail_kategori_lalu.get('Transportasi', 0),
        'tagihan_bulan_lalu': detail_kategori_lalu.get('Tagihan', 0),
        'pendidikan_bulan_lalu': detail_kategori_lalu.get('Pendidikan', 0),
        'avg_pengeluaran_2bln': avg_pengeluaran_2bln,
        'pemasukan_vs_bulan_lalu': pemasukan_vs_lalu
    }
    
    # Ubah ke DataFrame
    X_input = pd.DataFrame([input_data])
    
    # Selaraskan struktur & urutan kolom berdasarkan file pkl feature_columns
    for col in feature_columns:
        if col not in X_input.columns:
            X_input[col] = 0
            
    X_input = X_input[feature_columns]
    
    # Prediksi nilai probabilitas kelas 1 (Defisit)
    proba_defisit = clf_model.predict_proba(X_input)[0][1]
    
    return proba_defisit * 100