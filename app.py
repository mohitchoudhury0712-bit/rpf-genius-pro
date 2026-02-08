import streamlit as st
import google.generativeai as genai
from pypdf import PdfReader
from docx import Document
from docx.shared import RGBColor
import pandas as pd
import io
import os
import json
import hashlib

# --- 1. CONFIGURATION ---
st.set_page_config(
    page_title="RFP Genius Pro", 
    page_icon="⚡", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- 2. INTERNAL CSS ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@300;400;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Poppins', sans-serif; }
    .stApp { background-color: #f3f4f6; }
    [data-testid="stSidebar"] { background-color: #0f172a; }
    [data-testid="stSidebar"] * { color: #e2e8f0 !important; }
    .stButton > button {
        background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
        color: white; border: none; border-radius: 8px; padding: 0.5rem 1rem; font-weight: 600;
    }
    .login-header { font-size: 2.5rem; font-weight: 800; color: #4f46e5; text-align: center; }
    #MainMenu {visibility: hidden;} footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# --- 3. API SETUP ---
# ⚠️ Apni API Key yahan paste karein
# Purana: api_key = "AIzaSy..."  <-- ISE HATA DEIN
# Naya:
try:
    api_key = st.secrets["GOOGLE_API_KEY"]
except:
    # Agar local chala rahe ho toh ye use hoga (Backup)
    api_key = "AIzaSyCRkG-UH7S0Q5f5_5-XrkeyWi663oiH-_w"
genai.configure(api_key=api_key)

# --- DATABASE CONSTANTS ---
USERS_DB_FILE = "users_db.json"
COUNTRY_CODES = ["🇮🇳 India (+91)", "🇺🇸 USA (+1)", "🇬🇧 UK (+44)", "🇨🇦 Canada (+1)", "🇦🇪 UAE (+971)"]

# --- 4. BACKEND FUNCTIONS (FULLY EXPANDED TO FIX ERROR) ---

def load_users():
    # Check if file exists
    if not os.path.exists(USERS_DB_FILE):
        return {}
    
    # Try to read file safely
    try:
        with open(USERS_DB_FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_user(email, password, phone):
    users = load_users()
    # Save new user
    users[email] = {
        "password": hashlib.sha256(password.encode()).hexdigest(),
        "phone": phone
    }
    with open(USERS_DB_FILE, "w") as f:
        json.dump(users, f)

def check_login(email, password):
    users = load_users()
    # Check credentials
    if email in users:
        stored_pwd = users[email]["password"]
        input_pwd = hashlib.sha256(password.encode()).hexdigest()
        if stored_pwd == input_pwd:
            return True
    return False

def get_user_brain_file(email):
    # Create safe filename
    safe = "".join([c if c.isalnum() else "_" for c in email])
    return f"brain_{safe}.txt"

def save_brain_memory(email, text):
    filename = get_user_brain_file(email)
    with open(filename, "w", encoding="utf-8") as f:
        f.write(text)

def load_brain_memory(email):
    f_name = get_user_brain_file(email)
    if os.path.exists(f_name):
        with open(f_name, "r", encoding="utf-8") as f:
            return f.read()
    else:
        return ""

def get_working_model_name():
    # Find working model
    try:
        for m in genai.list_models():
            if 'generateContent' in m.supported_generation_methods and 'gemini' in m.name:
                return m.name
        return "gemini-pro"
    except:
        return "gemini-pro"

def extract_text_from_files(files):
    text = ""
    for file in files:
        try:
            # Check file type
            if file.name.endswith(".pdf"):
                reader = PdfReader(file)
                for page in reader.pages:
                    extracted = page.extract_text()
                    if extracted:
                        text += extracted + "\n"
            
            elif file.name.endswith(".docx"):
                doc = Document(file)
                for para in doc.paragraphs:
                    text += para.text + "\n"
            
            text += "\n"
        except Exception as e:
            st.error(f"Error reading file {file.name}: {e}")
    return text

def create_docx(text):
    doc = Document()
    doc.add_heading('RFP Responses', 0)
    
    lines = text.split('\n')
    for line in lines:
        clean_line = line.strip()
        if not clean_line:
            continue
            
        p = doc.add_paragraph()
        
        # Formatting Logic
        if clean_line.startswith("**Question") or clean_line.startswith("Question:") or clean_line.startswith("Q:"):
            run = p.add_run(clean_line)
            run.bold = True
            run.font.color.rgb = RGBColor(0, 0, 0)
        elif clean_line.startswith("**Answer") or clean_line.startswith("Answer:") or clean_line.startswith("A:"):
            run = p.add_run(clean_line)
            run.bold = False
        else:
            p.add_run(clean_line)
            
    bio = io.BytesIO()
    doc.save(bio)
    return bio.getvalue()

# ==========================================
# 🚀 APP LOGIC
# ==========================================

if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False

# --- LOGIN SCREEN ---
if not st.session_state['logged_in']:
    c1, c2, c3 = st.columns([1, 1.5, 1])
    with c2:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown('<div class="login-header">⚡ RFP Genius</div>', unsafe_allow_html=True)
        
        t1, t2 = st.tabs(["🔐 Login", "✨ Sign Up"])
        
        # Login Tab
        with t1:
            email = st.text_input("Email", key="l_email")
            pwd = st.text_input("Password", type="password", key="l_pwd")
            if st.button("🚀 Login", use_container_width=True):
                if check_login(email, pwd):
                    st.session_state['logged_in'] = True
                    st.session_state['user_email'] = email
                    st.session_state['knowledge_base'] = load_brain_memory(email)
                    st.rerun()
                else:
                    st.error("❌ Wrong Credentials")
        
        # Signup Tab
        with t2:
            n_email = st.text_input("New Email", key="s_email")
            cc, ph = st.columns([1.5, 3])
            with cc:
                code = st.selectbox("Code", COUNTRY_CODES)
            with ph:
                phone = st.text_input("Phone")
            n_pwd = st.text_input("Set Password", type="password", key="s_pwd")
            
            if st.button("✨ Create Account", use_container_width=True):
                if n_email and n_pwd:
                    save_user(n_email, n_pwd, f"{code} {phone}")
                    st.success("✅ Created! Go to Login.")
                else:
                    st.warning("Fill all fields.")

# --- DASHBOARD ---
else:
    c1, c2 = st.columns([3, 1])
    with c1:
        st.title("🚀 RFP Dashboard")
    with c2: 
        st.write(f"User: **{st.session_state['user_email']}**")
        if st.button("Log Out"):
            st.session_state['logged_in'] = False
            st.rerun()
    st.markdown("---")

    # --- SIDEBAR ---
    with st.sidebar:
        st.header("🧠 Brain Setup")
        st.info("Upload PDF or Word Documents (.docx)")
        
        files = st.file_uploader("Upload Docs", type=["pdf", "docx"], accept_multiple_files=True)
        
        if st.button("⚡ Train Brain", use_container_width=True):
            if files:
                with st.spinner("Reading Files..."):
                    txt = extract_text_from_files(files)
                    
                    curr = st.session_state.get('knowledge_base', '')
                    upd = curr + "\n" + txt
                    st.session_state['knowledge_base'] = upd
                    save_brain_memory(st.session_state['user_email'], upd)
                    
                    st.success("✅ Brain Trained!")
                    st.rerun()
                    
        st.divider()
        if st.session_state.get('knowledge_base'):
            st.success("Status: 🟢 READY")
            if st.button("🗑️ Clear Memory"):
                save_brain_memory(st.session_state['user_email'], "")
                st.session_state['knowledge_base'] = ""
                st.rerun()
        else:
            st.error("Status: 🔴 EMPTY")

    # --- MAIN CONTENT ---
    if not st.session_state.get('knowledge_base'):
        st.warning("👈 Please upload documents (PDF/DOCX) in the Sidebar and click 'Train Brain'.")
    else:
        t1, t2, t3 = st.tabs(["📊 Excel", "📄 Document (PDF/Word)", "💬 Chat"])
        model_name = get_working_model_name()
        
        # TAB 1: EXCEL
        with t1:
            st.subheader("Auto-Fill Excel")
            f = st.file_uploader("Upload Excel", type=["xlsx"])
            if f:
                df = pd.read_excel(f)
                c = st.selectbox("Question Column", df.columns)
                if st.button("🚀 Process Excel"):
                    pb = st.progress(0)
                    ans = []
                    m = genai.GenerativeModel(model_name)
                    
                    for i, r in df.iterrows():
                        try:
                            prompt = f"Context: {st.session_state['knowledge_base']}\nQ: {str(r[c])}"
                            ans.append(m.generate_content(prompt).text)
                        except:
                            ans.append("Error")
                        pb.progress((i+1)/len(df))
                        
                    df['AI_Answer'] = ans
                    b = io.BytesIO()
                    with pd.ExcelWriter(b, engine='openpyxl') as w:
                        df.to_excel(w, index=False)
                    st.download_button("Download Excel", b.getvalue(), "Filled.xlsx")
        
        # TAB 2: DOC/PDF RESPONSE (Direct Mode)
        with t2:
            st.subheader("Generate Response from File")
            f = st.file_uploader("Upload RFP (PDF or DOCX)", type=["pdf", "docx"])
            
            ans_len = st.radio("Answer Length:", ["Short & Direct", "Detailed & Explained"], horizontal=True)
            
            if f and st.button("✨ Generate Answers"):
                with st.spinner("Reading Document..."):
                    # Extract text
                    txt = extract_text_from_files([f])
                    
                    if not txt or len(txt.strip()) < 10:
                        st.error("❌ Error: Document empty or unreadable.")
                    else:
                        style = "Short sentences." if "Short" in ans_len else "Detailed paragraphs with bullets."
                        
                        prompt = f"""
                        ROLE: RFP Response Bot.
                        <CONTEXT>
                        {st.session_state['knowledge_base']}
                        </CONTEXT>
                        
                        <CLIENT_DOC>
                        {txt}
                        </CLIENT_DOC>
                        
                        INSTRUCTIONS:
                        1. Identify questions in <CLIENT_DOC>.
                        2. COPY QUESTION EXACTLY.
                        3. Answer using <CONTEXT>.
                        4. STYLE: {style}.
                        5. If info missing, write "[Data Missing]".
                        
                        OUTPUT:
                        **Question:** ...
                        **Answer:** ...
                        """
                        
                        try:
                            # Generate Response
                            res = genai.GenerativeModel(model_name).generate_content(prompt).text
                            
                            # Show Preview
                            st.markdown("### 📝 AI Generated Draft:")
                            st.markdown(res)
                            
                            # Download Button
                            st.download_button(
                                label="📥 Download Word Doc", 
                                data=create_docx(res), 
                                file_name="Response.docx",
                                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                use_container_width=True
                            )
                        except Exception as e:
                            st.error(f"Error: {e}")

        # TAB 3: CHAT
        with t3:
            q = st.chat_input("Ask Brain...")
            if q:
                st.write(f"You: {q}")
                res = genai.GenerativeModel(model_name).generate_content(f"Context: {st.session_state['knowledge_base']}\nQ: {q}").text
                st.write(f"AI: {res}")