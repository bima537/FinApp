import pickle
import streamlit as st

@st.cache_resource
def load_ai_components():
    with open('model/model_nlp.pkl', 'rb') as f: model_nlp = pickle.load(f)
    with open('model/tfidf.pkl', 'rb') as f: tfidf = pickle.load(f)
    with open('model/model_regresi.pkl', 'rb') as f: model_regresi = pickle.load(f)
    with open('model/le_kategori.pkl', 'rb') as f: le_kategori = pickle.load(f)
    return model_nlp, tfidf, model_regresi, le_kategori

try:
    model_nlp, tfidf, model_regresi, le_kategori = load_ai_components()
    models_loaded = True
except FileNotFoundError:
    models_loaded = False

def prediksi_kategori_nlp(deskripsi_teks):
    teks_vector = tfidf.transform([deskripsi_teks])
    prediksi_kat_angka = model_nlp.predict(teks_vector)[0]
    return le_kategori.inverse_transform([prediksi_kat_angka])[0]