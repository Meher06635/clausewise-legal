import streamlit as st
from models import db, User
from sqlalchemy.orm import Session
from app import app # Reusing the Flask app context for DB initialization if needed, or we can just use the models

def init_db():
    with app.app_context():
        db.create_all()

def login_user(identity, password):
    with app.app_context():
        user = User.query.filter((User.username == identity) | (User.email == identity)).first()
        if user and user.check_password(password):
            st.session_state["user_id"] = user.id
            st.session_state["username"] = user.username
            return True
    return False

def signup_user(username, email, password):
    with app.app_context():
        if User.query.filter_by(username=username).first() or User.query.filter_by(email=email).first():
            return False, "Username or Email already exists."
        
        new_user = User(username=username, email=email)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        return True, "Signup successful!"

def logout_user():
    for key in ["user_id", "username"]:
        if key in st.session_state:
            del st.session_state[key]
    st.rerun()

def is_logged_in():
    return "user_id" in st.session_state
