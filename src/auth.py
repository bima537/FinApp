from database import supabase

def login_user(email, password):
    return supabase.auth.sign_in_with_password({"email": email, "password": password})

def register_user(email, password):
    return supabase.auth.sign_up({"email": email, "password": password})

def logout_user():
    return supabase.auth.sign_out()