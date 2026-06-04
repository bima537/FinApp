import streamlit as st

# Import fungsi
import ai_models as ai
import auth

# Import file tampilan
import tampilan_dashboard
import tampilan_input

st.set_page_config(page_title="Smart CashFlow")

if "logged_in" not in st.session_state: st.session_state.logged_in = False
if "user_email" not in st.session_state: st.session_state.user_email = ""

# LOGIN / REGISTER
if not st.session_state.logged_in:
    st.title("Akses Masuk Smart CashFlow")
    tab_login, tab_register = st.tabs(["Masuk (Login)", "Daftar Akun Baru"])
    
    with tab_login:
        email_login = st.text_input("Email Mahasiswa", key="login_email")
        password_login = st.text_input("Kata Sandi", type="password", key="login_pass")
        if st.button("Masuk", use_container_width=True):
            try:
                auth.login_user(email_login, password_login)
                st.session_state.logged_in = True
                st.session_state.user_email = email_login
                st.rerun()
            except Exception:
                st.error("Gagal Masuk: Email atau kata sandi salah!")

    with tab_register:
        email_reg = st.text_input("Email Mahasiswa", key="reg_email")
        password_reg = st.text_input("Buat Kata Sandi", type="password", key="reg_pass")
        if st.button("Daftar Sekarang", use_container_width=True):
            try:
                auth.register_user(email_reg, password_reg)
                st.success("Akun berhasil dibuat! Silakan pindah ke tab 'Masuk'.")
            except Exception as e:
                st.error(f"Gagal Mendaftar: {e}")

# SIDEBAR
else:
    st.sidebar.write(f" **{st.session_state.user_email}**")
    
    # Menu Navigasi Antar Halaman
    pilihan_halaman = st.sidebar.radio("Navigasi Menu:", ["📊 Dashboard Analisis", "📝 Transaksi"])
    
    if st.sidebar.button("Keluar (Logout)", use_container_width=True):
        auth.logout_user()
        st.session_state.logged_in = False
        st.session_state.user_email = ""
        st.rerun()

    st.title("Smart CashFlow Pro")
    st.markdown("---")

    if pilihan_halaman == "📊 Dashboard Analisis":
        tampilan_dashboard.render_halaman_dashboard()
    elif pilihan_halaman == "📝 Transaksi":
        tampilan_input.render_halaman_input()