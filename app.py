import streamlit as st
import sqlite3
import bcrypt
from datetime import datetime, date
import base64

# ---------------- PAGE ----------------
st.set_page_config(
    page_title="Ani Defteri",
    page_icon="📖",
    layout="wide"
)

# ---------------- SESSION ----------------
if "user" not in st.session_state:
    st.session_state.user = None

if "edit_id" not in st.session_state:
    st.session_state.edit_id = None

# ---------------- DB ----------------
conn = sqlite3.connect("ani_defteri.db", check_same_thread=False)
conn.row_factory = sqlite3.Row
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS users (
    username TEXT UNIQUE,
    password BLOB,
    question TEXT,
    answer TEXT
)
""")

c.execute("""
CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT,
    note TEXT,
    created_at TEXT,
    category TEXT DEFAULT 'Genel',
    mood TEXT DEFAULT '🙂',
    image TEXT
)
""")

conn.commit()

# ---------------- PASSWORD ----------------
def hash_pw(p):
    return bcrypt.hashpw(p.encode(), bcrypt.gensalt())

def check_pw(p, hashed):
    try:
        if isinstance(hashed, str):
            hashed = hashed.encode()
        return bcrypt.checkpw(p.encode(), hashed)
    except Exception:
        return False

# ---------------- USERS ----------------
def register_user(u, p, q, a):
    try:
        c.execute("""
        INSERT INTO users (username,password,question,answer)
        VALUES (?,?,?,?)
        """, (u, hash_pw(p), q, hash_pw(a.strip().casefold())))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def login_user(u, p):
    c.execute("SELECT * FROM users WHERE username=?", (u,))
    user = c.fetchone()

    if not user:
        return None

    stored_pw = user["password"]

    if isinstance(stored_pw, str):
        stored_pw = stored_pw.encode()

    try:
        if bcrypt.checkpw(p.encode(), stored_pw):
            return user
    except Exception:
        return None

    return None

def get_question(u):
    if not u:
        return None
    c.execute("SELECT question FROM users WHERE username=?", (u,))
    return c.fetchone()

def check_answer(u, a):
    c.execute("SELECT answer FROM users WHERE username=?", (u,))
    d = c.fetchone()
    if d:
        try:
            return bcrypt.checkpw(a.strip().casefold().encode(), d["answer"])
        except Exception:
            return False
    return False

def reset_password(u, new_p):
    c.execute("UPDATE users SET password=? WHERE username=?",
              (hash_pw(new_p), u))
    conn.commit()

# ---------------- NOTES ----------------
def add_note(u, n, cat, mood, img):
    now = datetime.now().strftime("%d.%m.%Y %H:%M")
    c.execute("""
    INSERT INTO notes (username,note,created_at,category,mood,image)
    VALUES (?,?,?,?,?,?)
    """, (u, n, now, cat, mood, img))
    conn.commit()

def get_notes(u):
    c.execute("SELECT * FROM notes WHERE username=? ORDER BY id DESC", (u,))
    return c.fetchall()

def delete_note(i):
    c.execute("DELETE FROM notes WHERE id=?", (i,))
    conn.commit()

def update_note(i, t):
    c.execute("UPDATE notes SET note=? WHERE id=?", (t, i))
    conn.commit()

def encode_image(file):
    if file:
        return base64.b64encode(file.read()).decode()
    return None

# 🔥 ADVANCED SEARCH (NEW)
def advanced_search(u, query, category, mood):
    sql = "SELECT * FROM notes WHERE username=?"
    params = [u]

    if query:
        sql += " AND note LIKE ?"
        params.append(f"%{query}%")

    if category != "Tümü":
        sql += " AND category=?"
        params.append(category)

    if mood != "Tümü":
        sql += " AND mood=?"
        params.append(mood)

    sql += " ORDER BY id DESC"

    c.execute(sql, params)
    return c.fetchall()

# ---------------- UI ----------------
st.markdown("""
<style>
.stApp {
    background: linear-gradient(rgba(0,0,0,0.6), rgba(0,0,0,0.6)),
    url("https://images.unsplash.com/photo-1501004318641-b39e6451bec6");
    background-size: cover;
}

.title {
    text-align:center;
    font-size:60px;
    font-weight:900;
    color:black;
}

.card {
    background: rgba(255,255,255,0.12);
    padding:20px;
    border-radius:15px;
}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="title">📖 ANI DEFTERİ</div>', unsafe_allow_html=True)

# ================= LOGIN =================
if st.session_state.user is None:

    st.markdown('<div class="card">', unsafe_allow_html=True)

    st.subheader("Giriş / Kayıt")

    u = st.text_input("Kullanıcı")
    p = st.text_input("Şifre", type="password")

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Giriş"):
            user = login_user(u, p)
            if user:
                st.session_state.user = u
                st.rerun()
            else:
                st.error("Hatalı giriş")

    with col2:
        q = st.text_input("Güvenlik sorusu", key="reg_q")
        a = st.text_input("Cevap", key="reg_a")

        if st.button("Kayıt"):
            if register_user(u, p, q, a):
                st.success("Kayıt başarılı")
            else:
                st.warning("Kullanıcı var")

    st.markdown("---")

    fp = st.text_input("Şifremi Unuttum Kullanıcı", key="fp_user")

    if fp:
        q = get_question(fp)

        if q and q["question"]:
            st.info(q["question"])

            ans = st.text_input("Cevap", key=f"ans_{fp}")
            newp = st.text_input("Yeni şifre", type="password", key=f"newp_{fp}")

            if st.button("Sıfırla", key=f"reset_{fp}"):
                if check_answer(fp, ans):
                    reset_password(fp, newp)
                    st.success("Şifre değişti")
                else:
                    st.error("Hatalı cevap")

    st.markdown('</div>', unsafe_allow_html=True)

# ================= APP =================
else:

    st.sidebar.write(f"👤 {st.session_state.user}")

    if st.sidebar.button("Çıkış"):
        st.session_state.user = None
        st.rerun()

    st.markdown('<div class="card">', unsafe_allow_html=True)

    st.markdown("### 📝 Bugün ne düşünüyorsun?")

    with st.form("note_form", clear_on_submit=True):

        col1, col2 = st.columns(2)
        category = col1.selectbox("Kategori", ["Genel","Okul","İş","Özel","Seyahat"])
        mood = col2.selectbox("Mood", ["🙂","😊","😢","😡","😍","😴"])

        note = st.text_area("Notun", placeholder="Bugün neler oldu?")

        image_file = st.file_uploader("Fotoğraf ekle", type=["png","jpg","jpeg"])

        submitted = st.form_submit_button("Kaydet")

        if submitted and note.strip():
            add_note(
                st.session_state.user,
                note,
                category,
                mood,
                encode_image(image_file)
            )
            st.rerun()

    # 🔎 ADVANCED SEARCH UI
    st.markdown("### 🔎 Gelişmiş Arama")

    col1, col2, col3 = st.columns(3)

    query = col1.text_input("Kelime ara", key="adv_query")

    category_filter = col2.selectbox(
        "Kategori",
        ["Tümü", "Genel", "Okul", "İş", "Özel", "Seyahat"]
    )

    mood_filter = col3.selectbox(
        "Mood",
        ["Tümü", "🙂", "😊", "😢", "😡", "😍", "😴"]
    )

    st.markdown("### 📚 Anılar")

    today = date.today().strftime("%d.%m.%Y")
    st.caption(f"📅 Bugün: {today}")

    notes = advanced_search(
        st.session_state.user,
        query,
        category_filter,
        mood_filter
    )

    for n in notes:

        st.markdown('<div class="card">', unsafe_allow_html=True)

        st.write(f"{n['mood']} **{n['category']}**")
        st.write(n["note"])
        st.caption(n["created_at"])

        if n["image"]:
            st.image(base64.b64decode(n["image"]))

        c1, c2 = st.columns(2)

        if c1.button("✏️", key=f"e{n['id']}"):
            st.session_state.edit_id = n["id"]

        if c2.button("🗑️", key=f"d{n['id']}"):
            delete_note(n["id"])
            st.rerun()

        if st.session_state.edit_id == n["id"]:
            new = st.text_area("Düzenle", n["note"], key=f"x{n['id']}")
            if st.button("Kaydet", key=f"s{n['id']}"):
                update_note(n["id"], new)
                st.session_state.edit_id = None
                st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)