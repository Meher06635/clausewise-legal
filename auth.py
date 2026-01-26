import streamlit as st
from models import User
from database import db_session

def login_user(identity, password):
    user = User.query.filter((User.username == identity) | (User.email == identity)).first()
    if user and user.check_password(password):
        st.session_state["user_id"] = user.id
        st.session_state["username"] = user.username
        return True
    return False

def signup_user(username, email, password):
    if User.query.filter_by(username=username).first() or User.query.filter_by(email=email).first():
        return False, "Username or Email already exists."
    
    new_user = User(username=username, email=email)
    new_user.set_password(password)
    db_session.add(new_user)
    db_session.commit()
    return True, "Signup successful!"

def logout_user():
    for key in ["user_id", "username"]:
        if key in st.session_state:
            del st.session_state[key]
    st.rerun()

def is_logged_in():
    return "user_id" in st.session_state
