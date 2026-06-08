import json
import os
import streamlit as st

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_FILE = os.path.join(BASE_DIR, "users.json")


def load_users():
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, "r", encoding="utf-8") as file:
                return json.load(file)
        except (json.JSONDecodeError, OSError):
            return {}
    return {}


def save_users(users):
    with open(USERS_FILE, "w", encoding="utf-8") as file:
        json.dump(users, file, indent=2)


def set_page(page_name):
    st.query_params.clear()
    st.query_params["page"] = page_name

def set_background(image_url):
    st.markdown(
        f"""
        <style>
        .stApp {{
            background:
                linear-gradient(135deg, rgba(9, 13, 24, 0.92), rgba(13, 20, 37, 0.88)),
                url("{image_url}") center center / cover no-repeat fixed;
        }}
        [data-testid="stAppViewContainer"] > .main {{
            background: transparent;
        }}
        .block-container {{
            max-width: 1120px;
            padding-top: 2rem;
            padding-bottom: 2rem;
        }}
        .auth-shell {{
            padding: 1.25rem 0 0.5rem;
        }}
        .auth-badge {{
            display: inline-block;
            padding: 0.35rem 0.85rem;
            border: 1px solid rgba(255, 184, 0, 0.35);
            border-radius: 999px;
            background: rgba(255, 184, 0, 0.12);
            color: #ffd56a;
            font-size: 0.82rem;
            letter-spacing: 0.04em;
            text-transform: uppercase;
        }}
        .auth-title {{
            margin: 1rem 0 0.5rem;
            font-size: clamp(2.4rem, 4vw, 4rem);
            font-weight: 700;
            line-height: 1.05;
            color: #f8fafc;
        }}
        .auth-copy {{
            max-width: 34rem;
            color: rgba(226, 232, 240, 0.86);
            font-size: 1rem;
            line-height: 1.75;
        }}
        .auth-card {{
            padding: 1.6rem;
            border-radius: 24px;
            border: 1px solid rgba(255, 255, 255, 0.08);
            background: rgba(8, 15, 30, 0.78);
            box-shadow: 0 24px 60px rgba(0, 0, 0, 0.28);
            backdrop-filter: blur(14px);
        }}
        .auth-card h3 {{
            margin-bottom: 0.2rem;
            color: #f8fafc;
        }}
        .auth-card p {{
            margin-top: 0;
            color: rgba(226, 232, 240, 0.74);
        }}
        div[data-testid="stForm"] {{
            border: 0;
            padding: 0;
        }}
        div[data-testid="stTextInput"] label p {{
            color: #dbe4f0;
            font-weight: 600;
        }}
        div[data-testid="stTextInput"] input {{
            border-radius: 14px;
            border: 1px solid rgba(255, 255, 255, 0.12);
            background: rgba(15, 23, 42, 0.62);
            color: #f8fafc;
        }}
        div[data-testid="stTextInput"] input:focus {{
            border-color: rgba(255, 184, 0, 0.72);
            box-shadow: 0 0 0 1px rgba(255, 184, 0, 0.32);
        }}
        div[data-testid="stButton"] > button,
        div[data-testid="stFormSubmitButton"] > button {{
            width: 100%;
            min-height: 3rem;
            border-radius: 14px;
            border: 0;
            font-weight: 700;
        }}
        div[data-testid="stFormSubmitButton"] > button {{
            background: linear-gradient(135deg, #f59e0b, #fbbf24);
            color: #161616;
        }}
        div[data-testid="stButton"] > button {{
            background: rgba(255, 255, 255, 0.06);
            color: #f8fafc;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_auth_header(title, subtitle):
    st.markdown(
        f"""
        <div class="auth-shell">
            <span class="auth-badge">Vehicle Monitoring Console</span>
            <div class="auth-title">{title}</div>
            <div class="auth-copy">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

def login_page():
    set_background(
        "https://thumbs.dreamstime.com/b/yellow-toy-jeep-wrangler-driving-miniature-sandy-beach-rocks-tropical-plants-against-vibrant-background-navigating-351974004.jpg"
    )
    left_col, right_col = st.columns([1.15, 0.85], gap="large")

    with left_col:
        render_auth_header(
            "Overload Vehicle Detection",
            "A clearer operator workspace for image checks, live camera monitoring, and Telegram alerts with browser-detected location.",
        )
        st.markdown(
            """
            <div class="auth-copy">
                Sign in to review uploaded truck images, run real-time monitoring, and trigger alerts only when detections need action.
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right_col:
        st.markdown(
            """
            <div class="auth-card">
                <h3>Sign in</h3>
                <p>Use your saved account to open the monitoring dashboard.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Open Dashboard", use_container_width=True)

        users = load_users()
        if submitted:
            if username in users and users[username] == password:
                st.session_state.logged_in = True
                st.session_state.username = username
                set_page("main")
                st.rerun()
            else:
                st.error("Invalid username or password.")

        if st.button("Create an account", use_container_width=True):
            set_page("register")
            st.rerun()

def register_page():
    set_background(
        "https://t3.ftcdn.net/jpg/11/33/22/60/360_F_1133226095_xzpWz9qzrDS0oS6yLQGIyipeweNB9i8J.jpg"
    )
    left_col, right_col = st.columns([1.15, 0.85], gap="large")

    with left_col:
        render_auth_header(
            "Create Operator Access",
            "Register a local operator profile so the team can move between upload review and live monitoring without leaving the app shell.",
        )

    with right_col:
        st.markdown(
            """
            <div class="auth-card">
                <h3>Register</h3>
                <p>Create a local username and password for this system.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.form("register_form"):
            new_username = st.text_input("New Username")
            new_password = st.text_input("New Password", type="password")
            submitted = st.form_submit_button("Create Account", use_container_width=True)

        users = load_users()
        if submitted:
            if new_username in users:
                st.error("Username already exists.")
            elif not new_username or not new_password:
                st.error("Username and password are required.")
            else:
                users[new_username] = new_password
                save_users(users)
                st.success("Registration successful. You can sign in now.")

        if st.button("Back to sign in", use_container_width=True):
            set_page("login")
            st.rerun()

def logout():
    st.session_state.logged_in = False
    st.session_state.username = ""
    set_page("login")
    st.rerun()
