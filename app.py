import streamlit as st
import streamlit.components.v1 as components
from groq import Groq
import google.generativeai as genai
import io
import re
import os
import json
import shelve
import threading
import time
import urllib.parse
import urllib.request
import contextlib
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from PIL import Image

# ================= APP CONFIG & BRANDING =================
st.set_page_config(
    page_title="Harsh's Lex & Tech Suite | Academic & Competitive App",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

ADMIN_EMAIL = "harshrajsoni92@gmail.com"
STORAGE_FILE = "user_memory_store.db"

def clean_html(raw_html):
    return "\n".join(line.lstrip() for line in raw_html.splitlines() if line.strip())

# ================= PERSISTENT STORAGE ENGINE =================
def load_user_memory():
    default_data = {
        "last_course": "💻 BCA",
        "last_semester": "Semester 1",
        "last_subject": "🐍 Python Programming",
        "last_topic": "Python Architecture, Bytecode & Memory Management",
        "study_history": {},
        "ai_memory": {},
        "feedback_list": [],
        "xp_points": 150,
        "streak_days": 4
    }
    try:
        with shelve.open(STORAGE_FILE) as db:
            return dict(db.get("user_state", default_data))
    except Exception:
        return default_data

def save_user_memory():
    try:
        with shelve.open(STORAGE_FILE) as db:
            db["user_state"] = {
                "last_course": st.session_state.current_course,
                "last_semester": st.session_state.current_semester,
                "last_subject": st.session_state.current_subject,
                "last_topic": st.session_state.current_topic,
                "study_history": st.session_state.study_history,
                "ai_memory": st.session_state.ai_memory,
                "feedback_list": st.session_state.feedback_list,
                "xp_points": st.session_state.xp_points,
                "streak_days": st.session_state.streak_days
            }
    except Exception:
        pass

saved_state = load_user_memory()

state_defaults = {
    "system_booted": False,
    "current_course": saved_state.get("last_course", "💻 BCA"),
    "current_semester": saved_state.get("last_semester", "Semester 1"),
    "current_subject": saved_state.get("last_subject", "🐍 Python Programming"),
    "current_topic": saved_state.get("last_topic", ""),
    "study_history": saved_state.get("study_history", {}),
    "ai_memory": saved_state.get("ai_memory", {}),
    "feedback_list": saved_state.get("feedback_list", []),
    "xp_points": saved_state.get("xp_points", 150),
    "streak_days": saved_state.get("streak_days", 4),
    "feedback_popup_shown": False,
    "trigger_feedback_modal": False,
    "generated_gallery_sheets": [],
    "active_sheet_index": None,
    "flashcards_data": [],
    "cheatsheet_html": "",
    "predictor_result": None,
    "active_exam_questions": [],
    "exam_user_answers": {},
    "exam_submitted": False,
    "mock_page": 0,
    "dpp_questions": [],
    "dpp_user_answers": {},
    "dpp_submitted": False,
    "dpp_page": 0,
    "pyq_questions": [],
    "pyq_user_answers": {},
    "pyq_submitted": False,
    "pyq_page": 0,
    "notebook_cells": [
        {
            "id": 1,
            "code": "# Python Lab Cell 1\ndeveloper = 'Harsh Raj Soni'\ncollege = 'MLK PG College, Balrampur'\nprint(f'App Active | Developer: {developer} ({college})')",
            "output": "",
            "error": ""
        }
    ]
}

for k, v in state_defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

def add_student_xp(amount=25):
    st.session_state.xp_points = st.session_state.get("xp_points", 150) + amount
    save_user_memory()

def get_student_rank(xp):
    if xp < 300:
        return "🌱 Rising Scholar"
    elif xp < 600:
        return "⚡ Pro Aspirant"
    elif xp < 1200:
        return "🔥 Exam Conqueror"
    return "👑 Grandmaster"

# ================= DUAL ANTI-SLEEP ENGINE =================
app_public_url = st.secrets.get("APP_URL", "")

def run_server_keep_alive(target_url):
    while True:
        try:
            if target_url and target_url.startswith("http"):
                req = urllib.request.Request(target_url, headers={"User-Agent": "AlwaysOn-Heartbeat/1.0"})
                urllib.request.urlopen(req, timeout=10).read()
        except Exception:
            pass
        time.sleep(240)

if "heartbeat_started" not in st.session_state:
    st.session_state.heartbeat_started = True
    t = threading.Thread(target=run_server_keep_alive, args=(app_public_url,), daemon=True)
    t.start()

components.html(
    """
    <script>
    (function() {
        if (!window.__suiteKeepAliveInstalled) {
            window.__suiteKeepAliveInstalled = true;
            setInterval(function() {
                try {
                    fetch(window.location.href, { method: 'GET', cache: 'no-store' }).catch(function(){});
                } catch (e) {}
            }, 150000);
        }
    })();
    </script>
    """,
    height=0,
    width=0
)

# ================= BENTO AURORA THEME PALETTES =================
THEME_PALETTES = {
    "💻 BCA": {
        "mesh1": "#0B2545",
        "mesh2": "#13315C",
        "base": "#060B19",
        "accent": "#38BDF8",
        "accent2": "#818CF8",
        "glow": "rgba(56, 189, 248, 0.28)",
        "card": "rgba(13, 22, 42, 0.72)",
        "border": "rgba(56, 189, 248, 0.35)"
    },
    "⚖️ Law": {
        "mesh1": "#380D24",
        "mesh2": "#24133D",
        "base": "#090612",
        "accent": "#FB7185",
        "accent2": "#C084FC",
        "glow": "rgba(251, 113, 133, 0.28)",
        "card": "rgba(26, 15, 34, 0.72)",
        "border": "rgba(251, 113, 133, 0.35)"
    },
    "🩺 NEET": {
        "mesh1": "#063729",
        "mesh2": "#0C2D48",
        "base": "#040E14",
        "accent": "#2DD4BF",
        "accent2": "#34D399",
        "glow": "rgba(45, 212, 191, 0.28)",
        "card": "rgba(9, 28, 34, 0.72)",
        "border": "rgba(45, 212, 191, 0.35)"
    },
    "⚙️ JEE": {
        "mesh1": "#3B1A08",
        "mesh2": "#27173A",
        "base": "#0B0814",
        "accent": "#FB923C",
        "accent2": "#F43F5E",
        "glow": "rgba(251, 146, 60, 0.28)",
        "card": "rgba(28, 18, 28, 0.72)",
        "border": "rgba(251, 146, 60, 0.35)"
    },
    "🏛️ UPSC": {
        "mesh1": "#29124A",
        "mesh2": "#102A43",
        "base": "#070614",
        "accent": "#C084FC",
        "accent2": "#60A5FA",
        "glow": "rgba(192, 132, 252, 0.28)",
        "card": "rgba(20, 15, 40, 0.72)",
        "border": "rgba(192, 132, 252, 0.35)"
    }
}

if st.session_state.current_course not in THEME_PALETTES:
    st.session_state.current_course = "💻 BCA"

active_theme = THEME_PALETTES[st.session_state.current_course]

groq_key = st.secrets.get("GROQ_API_KEY", None)
gemini_key = st.secrets.get("GEMINI_API_KEY", None)
gmail_app_password = st.secrets.get("GMAIL_APP_PASSWORD", None)

# ================= AUTOMATIC BACKGROUND GMAIL SMTP SENDER =================
def send_auto_smtp_email(sender_name, student_email, stream_name, rating_str, feedback_text, app_pwd):
    if not app_pwd:
        return False, "No App Password"
    try:
        clean_pwd = app_pwd.replace(" ", "").strip()
        msg = MIMEMultipart("alternative")
        msg["From"] = f"Harsh's Lex & Tech Suite <{ADMIN_EMAIL}>"
        msg["To"] = ADMIN_EMAIL
        if student_email and "@" in student_email:
            msg["Reply-To"] = student_email
        msg["Subject"] = f"⭐ New App Rating ({rating_str.split(' ')[0]}) from {sender_name}"

        html_body = f"""
        <div style="font-family: sans-serif; max-width: 580px; border: 2px solid #38BDF8; border-radius: 16px; padding: 22px; background: #0F172A; color: #F8FAFC;">
            <h2 style="color: #38BDF8; margin-top: 0;">⚖️ Harsh's Lex & Tech Suite — Student Review</h2>
            <p style="font-size: 14px; color: #CBD5E1;">Hello <b>Harsh Raj Soni</b>, ek student ne aapke app par naya review submit kiya hai:</p>
            <table style="width: 100%; border-collapse: collapse; margin: 14px 0; font-size: 14px; color: #F8FAFC;">
                <tr><td style="padding: 8px; border-bottom: 1px solid #334155;"><b>Student Name:</b></td><td style="padding: 8px; border-bottom: 1px solid #334155;">{sender_name}</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #334155;"><b>Student Email:</b></td><td style="padding: 8px; border-bottom: 1px solid #334155;">{student_email if student_email else 'Not provided'}</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #334155;"><b>Course & Semester:</b></td><td style="padding: 8px; border-bottom: 1px solid #334155;">{stream_name}</td></tr>
                <tr><td style="padding: 8px; border-bottom: 1px solid #334155;"><b>Rating:</b></td><td style="padding: 8px; border-bottom: 1px solid #334155; color: #FBBF24; font-weight: bold;">{rating_str}</td></tr>
            </table>
            <div style="background: #1E293B; border-left: 4px solid #38BDF8; padding: 12px 16px; border-radius: 8px; margin-top: 12px;">
                <div style="font-size: 12px; color: #94A3B8; margin-bottom: 4px;"><b>Feedback Message:</b></div>
                <div style="font-size: 14.5px; color: #FFFFFF; line-height: 1.5;">{feedback_text}</div>
            </div>
        </div>
        """
        msg.attach(MIMEText(html_body, "html"))

        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=12) as server:
            server.login(ADMIN_EMAIL, clean_pwd)
            server.sendmail(ADMIN_EMAIL, ADMIN_EMAIL, msg.as_string())
        return True, "Delivered"
    except Exception as e:
        return False, str(e)

# ================= RATING & FEEDBACK POPUP DIALOG =================
def render_feedback_form_contents(context_key="modal"):
    st.markdown(clean_html(f"""
    <div class="bento-card" style="padding:14px 18px; margin-bottom:12px;">
        <div style="font-size:16px; font-weight:700; color:{active_theme['accent']};">⭐ Rate & Share Your Feedback</div>
        <div style="font-size:12px; color:#CBD5E1; margin-top:2px;">
            Submit karte hi aapka feedback seedhe Developer <b>Harsh Raj Soni</b> (<code>{ADMIN_EMAIL}</code>) ke Gmail inbox mein jayega.
        </div>
    </div>
    """), unsafe_allow_html=True)

    star_options = [
        "⭐⭐⭐⭐⭐ (5/5 - Super Smooth & Helpful!)",
        "⭐⭐⭐⭐ (4/5 - Bohot Badhiya App Hai)",
        "⭐⭐⭐ (3/5 - Achha Hai)",
        "⭐⭐ (2/5 - Needs Improvement)",
        "⭐ (1/5 - Issue Aa Raha Hai)"
    ]
    chosen_stars = st.radio("Select Star Rating:", star_options, index=0, key=f"fb_stars_{context_key}")

    c_n, c_e = st.columns(2)
    with c_n:
        fb_name = st.text_input("Aapka Naam:", placeholder="e.g. Aman Verma", key=f"fb_name_{context_key}")
    with c_e:
        fb_user_email = st.text_input("Aapka Email (Optional):", placeholder="student@gmail.com", key=f"fb_uemail_{context_key}")

    fb_msg = st.text_area(
        "Aapka Feedback / Feature Idea:",
        placeholder="Semester syllabus, UI ya Notes kaise lage? Zaroor batayein...",
        height=90,
        key=f"fb_msg_{context_key}"
    )

    if st.button("🚀 Submit Rating & Send to Harsh", key=f"fb_sub_{context_key}", type="primary", use_container_width=True):
        sender = fb_name.strip() if fb_name.strip() else "Anonymous Student"
        u_mail = fb_user_email.strip()
        comment = fb_msg.strip() if fb_msg.strip() else "Loved the Semester-wise App!"
        rating_short = chosen_stars.split(" ")[0]
        stream_tag = f"{st.session_state.current_course} ({st.session_state.current_semester})"

        entry = {
            "name": sender,
            "email": u_mail,
            "course": stream_tag,
            "rating": rating_short,
            "full_rating": chosen_stars,
            "message": comment,
            "time": time.strftime("%d %b %Y, %I:%M %p")
        }
        st.session_state.feedback_list.insert(0, entry)
        st.session_state.feedback_popup_shown = True
        st.session_state.trigger_feedback_modal = False
        add_student_xp(50)

        active_pwd = gmail_app_password if gmail_app_password else st.session_state.get("manual_gmail_pwd", "")

        if active_pwd:
            with st.spinner("Sending feedback automatically to harshrajsoni92@gmail.com..."):
                sent_ok, _ = send_auto_smtp_email(
                    sender, u_mail, stream_tag, chosen_stars, comment, active_pwd
                )
            if sent_ok:
                st.balloons()
                st.success(f"✅ Shukriya {sender}! Aapka review `{ADMIN_EMAIL}` par deliver ho gaya (+50 XP)!")
                return

        subject_line = f"App Rating {rating_short} from {sender} ({stream_tag})"
        body_line = f"Student: {sender}\nCourse & Semester: {stream_tag}\nRating: {chosen_stars}\n\nFeedback:\n{comment}"
        gmail_web_link = f"https://mail.google.com/mail/?view=cm&fs=1&to={ADMIN_EMAIL}&su={urllib.parse.quote(subject_line)}&body={urllib.parse.quote(body_line)}"

        st.success("🎉 Rating save ho gayi (+50 XP)! Instant Gmail dispatch ke liye niche tap karein:")
        st.markdown(f'<a href="{gmail_web_link}" target="_blank" style="background:#EA4335; color:#FFF; padding:8px 16px; border-radius:10px; font-weight:700; text-decoration:none; display:inline-block;">📧 Send via Gmail ({ADMIN_EMAIL})</a>', unsafe_allow_html=True)

if hasattr(st, "dialog"):
    @st.dialog("⭐ Rate & Feedback — Harsh's Lex & Tech Suite")
    def open_feedback_popup_dialog():
        render_feedback_form_contents(context_key="popup_dlg")
elif hasattr(st, "experimental_dialog"):
    @st.experimental_dialog("⭐ Rate & Feedback — Harsh's Lex & Tech Suite")
    def open_feedback_popup_dialog():
        render_feedback_form_contents(context_key="popup_dlg")
else:
    def open_feedback_popup_dialog():
        with st.expander("⭐ Rate & Feedback Popup", expanded=True):
            render_feedback_form_contents(context_key="popup_fallback")

# ================= SEMESTER & STAGE-AWARE MASTER COURSE DATABASE =================
COURSE_DATABASE = {
    "💻 BCA": {
        "full_title": "Bachelor of Computer Applications (BCA)",
        "stage_label": "📅 Select Semester:",
        "semesters": {
            "Semester 1": {
                "🐍 Python Programming": {
                    "units": "Unit 1: Python Architecture & Bytecode • Unit 2: Control Flow & Loops • Unit 3: Functions & Scope • Unit 4: Lists, Tuples, Dicts & Sets • Unit 5: File Handling & Exceptions",
                    "topics": [
                        "Python Architecture, Bytecode (.pyc) & PVM Memory Management",
                        "Control Flow, Loops, For-Else Construct & Prime/Fibonacci Logic",
                        "Functions, LEGB Scope Rule, Recursion & Lambda Expressions",
                        "Data Structures: Lists, Tuples, Dictionaries & Sets Operations",
                        "File Handling (Read/Write Modes) & Exception Handling (Try-Except)"
                    ],
                    "pyqs_years": ["BCA Sem-1 University Paper 2025", "BCA Sem-1 University Paper 2024", "BCA Sem-1 Model Paper"]
                },
                "🖥️ Computer System Architecture (CSA)": {
                    "units": "Unit 1: Number Systems & Logic Gates • Unit 2: Boolean Algebra & K-Maps • Unit 3: Adders, MUX & Flip-Flops • Unit 4: CPU Registers & Instruction Cycle • Unit 5: Cache & Memory",
                    "topics": [
                        "Logic Gates, De-Morgan's Theorem & Universal Gates (NAND/NOR)",
                        "Half Adder & Full Adder Circuit Design with Truth Table",
                        "K-Map (Karnaugh Map) 4-Variable Minimization & Grouping Rules",
                        "Flip-Flops (SR, JK, D, T) & Master-Slave Race Around Condition",
                        "Instruction Cycle (Fetch-Decode-Execute) & Cache Memory Mapping"
                    ],
                    "pyqs_years": ["BCA Sem-1 CSA Paper 2025", "BCA Sem-1 CSA Paper 2024", "BCA Sem-1 CSA Important Qs"]
                },
                "📐 Mathematics-I": {
                    "units": "Unit 1: Matrices, Rank & Determinants • Unit 2: Set Theory, Relations & POSET • Unit 3: Differential Calculus & Limits • Unit 4: Statistics & Probability",
                    "topics": [
                        "Matrix Multiplication, Rank, Echelon Form & Cayley-Hamilton Theorem",
                        "Set Theory, Equivalence Relations Proof & POSET Hasse Diagrams",
                        "L'Hopital's Rule for Limits & Leibnitz n-th Derivative Theorem",
                        "Mean, Median, Mode, Standard Deviation & Conditional Probability"
                    ],
                    "pyqs_years": ["BCA Sem-1 Maths Paper 2025", "BCA Sem-1 Maths Paper 2024"]
                }
            },
            "Semester 2": {
                "🌲 Data Structures": {
                    "units": "Unit 1: Arrays & Complexity • Unit 2: Linked Lists • Unit 3: Stacks & Queues • Unit 4: Trees & BST • Unit 5: Graphs & Sorting",
                    "topics": [
                        "Time & Space Complexity (Big-O, Omega, Theta Notations)",
                        "Singly, Doubly & Circular Linked List Operations",
                        "Stack Applications (Infix to Postfix) & Circular Queue",
                        "Binary Search Tree (BST) Traversals (Inorder, Preorder, Postorder)",
                        "Quick Sort, Merge Sort, Binary Search & BFS/DFS Graph Traversal"
                    ],
                    "pyqs_years": ["BCA Sem-2 Data Structures 2025", "BCA Sem-2 Data Structures 2024"]
                },
                "⚙️ Operating Systems": {
                    "units": "Unit 1: OS Architecture • Unit 2: Process & CPU Scheduling • Unit 3: Deadlocks • Unit 4: Memory Management & Paging",
                    "topics": [
                        "Process States, PCB & Context Switching",
                        "CPU Scheduling Algorithms (FCFS, SJF, Round Robin, Priority)",
                        "Deadlock Characterization & Banker's Avoidance Algorithm",
                        "Paging, Segmentation & Page Replacement (FIFO, LRU)"
                    ],
                    "pyqs_years": ["BCA Sem-2 Operating Systems 2025", "BCA Sem-2 OS Paper 2024"]
                },
                "🔌 Digital Electronics": {
                    "units": "Unit 1: Combinational Circuits • Unit 2: Encoders, Decoders & Multiplexers • Unit 3: Counters & Shift Registers",
                    "topics": [
                        "Multiplexer (4:1 & 8:1 MUX) and Demultiplexer Design",
                        "Binary Counters (Asynchronous Ripple vs Synchronous Counters)",
                        "Shift Registers (SISO, SIPO, PISO, PIPO) & Applications"
                    ],
                    "pyqs_years": ["BCA Sem-2 Digital Electronics 2024"]
                }
            },
            "Semester 3": {
                "🗄️ DBMS (Database)": {
                    "units": "Unit 1: ER Model & Relational Algebra • Unit 2: SQL Queries & Joins • Unit 3: Normalization (1NF to BCNF) • Unit 4: ACID Transactions",
                    "topics": [
                        "ER Diagram, Keys (Primary, Foreign, Candidate) & Relational Model",
                        "SQL Commands (DDL, DML, DCL), Joins & Subqueries",
                        "Functional Dependency & Normalization (1NF, 2NF, 3NF, BCNF)",
                        "ACID Properties, Concurrency Control & Two-Phase Locking"
                    ],
                    "pyqs_years": ["BCA Sem-3 DBMS Paper 2025", "BCA Sem-3 DBMS Paper 2024"]
                },
                "☕ OOPs with Java / C++": {
                    "units": "Unit 1: Classes & Objects • Unit 2: Inheritance & Polymorphism • Unit 3: Interfaces & Packages • Unit 4: Multithreading",
                    "topics": [
                        "Four Pillars: Encapsulation, Abstraction, Inheritance & Polymorphism",
                        "Method Overloading vs Overriding & Virtual Functions",
                        "Interfaces, Abstract Classes & Exception Handling",
                        "Multithreading Lifecycle & Synchronization"
                    ],
                    "pyqs_years": ["BCA Sem-3 OOPs Paper 2025", "BCA Sem-3 OOPs Paper 2024"]
                },
                "🌐 Computer Networks": {
                    "units": "Unit 1: OSI & TCP/IP Models • Unit 2: Data Link & MAC • Unit 3: IPv4/IPv6 Routing • Unit 4: Transport & Application Layer",
                    "topics": [
                        "OSI 7 Layers vs TCP/IP 4 Layers Architecture",
                        "IPv4 Addressing, Subnetting & CIDR Notation",
                        "TCP 3-Way Handshake vs UDP & Congestion Control",
                        "DNS, HTTP/HTTPS, DHCP & Network Security Basics"
                    ],
                    "pyqs_years": ["BCA Sem-3 Computer Networks 2025", "BCA Sem-3 CN Paper 2024"]
                }
            },
            "Semester 4": {
                "🕸️ Web Technologies": {
                    "units": "Unit 1: HTML5 & CSS3 • Unit 2: JavaScript DOM & ES6 • Unit 3: Backend PHP / Node.js • Unit 4: REST APIs & JSON",
                    "topics": [
                        "HTML5 Semantic Tags, CSS Flexbox & Responsive Grid",
                        "JavaScript DOM Manipulation, Events, Promises & Async/Await",
                        "Session vs Cookies & Form Validation",
                        "RESTful APIs, HTTP Methods (GET/POST/PUT/DELETE) & JSON"
                    ],
                    "pyqs_years": ["BCA Sem-4 Web Tech Paper 2025", "BCA Sem-4 Web Tech 2024"]
                },
                "🛠️ Software Engineering": {
                    "units": "Unit 1: SDLC & Agile Models • Unit 2: SRS & DFD • Unit 3: Software Testing • Unit 4: Project Management",
                    "topics": [
                        "SDLC Models: Waterfall, Iterative, Spiral & Agile Scrum",
                        "Software Requirement Specification (SRS) & Data Flow Diagrams (DFD)",
                        "Black-Box vs White-Box Testing, Unit & Integration Testing",
                        "COCOMO Cost Estimation Model & Risk Management"
                    ],
                    "pyqs_years": ["BCA Sem-4 Software Engg 2024"]
                }
            },
            "Semester 5 & 6": {
                "🤖 AI & Machine Learning": {
                    "units": "Unit 1: Search Algorithms • Unit 2: Supervised & Unsupervised Learning • Unit 3: Neural Networks • Unit 4: NLP",
                    "topics": [
                        "BFS, DFS, A* Heuristic Search & Minimax Algorithm",
                        "Linear Regression, Logistic Regression & Decision Trees",
                        "K-Means Clustering & Support Vector Machines (SVM)",
                        "Artificial Neural Networks, Backpropagation & Activation Functions"
                    ],
                    "pyqs_years": ["BCA Final Year AI/ML Paper 2025", "BCA Final Year AI/ML 2024"]
                },
                "☁️ Cloud & Cyber Security": {
                    "units": "Unit 1: IaaS, PaaS, SaaS • Unit 2: Virtualization & Docker • Unit 3: Cryptography & Ethical Hacking",
                    "topics": [
                        "Cloud Service Models (IaaS, PaaS, SaaS) & Deployment Types",
                        "Symmetric vs Asymmetric Encryption (AES, RSA) & Digital Signatures",
                        "OWASP Top 10 Vulnerabilities (SQL Injection, XSS) & Firewalls"
                    ],
                    "pyqs_years": ["BCA Final Year Cyber Security 2025"]
                }
            }
        }
    },
    "⚖️ Law": {
        "full_title": "Law & Judiciary (LL.B • BA LL.B • PCS-J • CLAT • AIBE)",
        "stage_label": "📅 Select Semester:",
        "semesters": {
            "Semester 1": {
                "🏛️ Constitutional Law-I": {
                    "units": "Preamble • Citizenship (Art 5–11) • Fundamental Rights (Art 12–35) • Writs (Art 32 & 226) • DPSP & Fundamental Duties (Art 36–51A)",
                    "topics": [
                        "Preamble, Basic Structure Doctrine (Kesavananda Bharati) & Salient Features",
                        "Definition of State (Article 12) & Judicial Review (Article 13)",
                        "Right to Equality (Articles 14–18) & Reasonable Classification",
                        "Six Fundamental Freedoms (Article 19) & Reasonable Restrictions",
                        "Right to Life & Personal Liberty (Article 21) & Due Process Evolution",
                        "Constitutional Remedies: Article 32 vs 226 & 5 Prerogative Writs"
                    ],
                    "pyqs_years": ["LL.B Sem-1 Constitutional Law 2025", "LL.B Sem-1 Constitution 2024", "CLAT / PCS-J Constitution"]
                },
                "📜 Law of Contract-I": {
                    "units": "Indian Contract Act 1872 (Sections 1–75): Offer, Acceptance, Consideration, Capacity, Free Consent, Void Agreements & Breach",
                    "topics": [
                        "Proposal (Offer), Acceptance & Revocation (Sections 2–9 ICA 1872)",
                        "Consideration (Sec 2(d) & Sec 25) & Privity of Contract Doctrine",
                        "Capacity to Contract & Minor's Agreement (Mohori Bibee v. Dharmodas Ghose)",
                        "Free Consent: Coercion, Undue Influence, Fraud, Misrepresentation & Mistake",
                        "Void Agreements (Sec 24–30) & Contingent Contracts (Sec 31–36)",
                        "Doctrine of Frustration (Sec 56), Quasi-Contracts (Sec 68–72) & Damages (Sec 73–75)"
                    ],
                    "pyqs_years": ["LL.B Sem-1 Contract Law 2025", "LL.B Sem-1 Contract 2024"]
                },
                "⚖️ Law of Torts & Consumer": {
                    "units": "Nature of Tort • General Defences • Vicarious Liability • Negligence • Strict & Absolute Liability • Consumer Protection Act 2019",
                    "topics": [
                        "Injuria Sine Damno vs Damnum Sine Injuria (Ashby v. White)",
                        "General Defences: Volenti Non Fit Injuria, Act of God & Necessity",
                        "Strict Liability (Rylands v. Fletcher) vs Absolute Liability (M.C. Mehta)",
                        "Negligence, Res Ipsa Loquitur & Vicarious Liability of State",
                        "Consumer Protection Act 2019: Consumer Rights & Three-Tier Commissions"
                    ],
                    "pyqs_years": ["LL.B Sem-1 Law of Torts 2025", "LL.B Sem-1 Torts 2024"]
                }
            },
            "Semester 2": {
                "🏛️ Constitutional Law-II": {
                    "units": "Union & State Executive (President, Governor, PM) • Parliament & State Legislatures • Supreme Court & High Courts • Emergency & Amendments (Art 352–368)",
                    "topics": [
                        "President vs Governor: Election, Ordinance & Pardoning Powers (Art 72 & 161)",
                        "Parliamentary Privileges, Anti-Defection Law (10th Schedule) & Money Bill",
                        "Supreme Court Jurisdiction (Original, Appellate, Advisory) & Collegium",
                        "Centre-State Legislative Relations (7th Schedule) & Pith and Substance",
                        "Emergency Provisions (Articles 352, 356, 360) & S.R. Bommai Case",
                        "Amendment of Constitution (Article 368) & Judicial Review"
                    ],
                    "pyqs_years": ["LL.B Sem-2 Constitutional Law-II 2025", "LL.B Sem-2 Constitution 2024"]
                },
                "📑 Special Contracts & TPA": {
                    "units": "Indemnity, Guarantee, Bailment, Pledge & Agency (Sec 124–238 ICA) • Transfer of Property Act 1882 • Specific Relief Act 1963",
                    "topics": [
                        "Contract of Indemnity vs Contract of Guarantee & Surety's Liability",
                        "Bailment, Pledge & Rights/Duties of Bailor and Bailee",
                        "Agency: Creation, Ratification & Principal-Agent Liability",
                        "TPA 1882: Ostensible Owner (Sec 41), Election (Sec 35) & Lis Pendens (Sec 52)",
                        "Types of Mortgages (Sec 58), Right of Redemption & Lease (Sec 105)"
                    ],
                    "pyqs_years": ["LL.B Sem-2 Special Contracts & TPA 2025", "LL.B Sem-2 TPA 2024"]
                },
                "👨‍👩‍👧 Family Law-I (Hindu Law)": {
                    "units": "Hindu Marriage Act 1955 • Hindu Succession Act 1956 (2005 Amendment) • Hindu Adoption & Maintenance Act 1956",
                    "topics": [
                        "Hindu Marriage Act 1955: Conditions (Sec 5), Void & Voidable Marriages (Sec 11–12)",
                        "Restitution of Conjugal Rights (Sec 9), Judicial Separation & Divorce (Sec 13 & 13B)",
                        "Hindu Succession Act: Mitakshara Coparcenary & Daughters' Rights (Vineeta Sharma)",
                        "Valid Adoption Conditions & Maintenance Rights under HAMA 1956"
                    ],
                    "pyqs_years": ["LL.B Sem-2 Hindu Law 2025", "LL.B Sem-2 Family Law-I 2024"]
                }
            },
            "Semester 3": {
                "⚔️ Criminal Law-I (BNS & IPC)": {
                    "units": "Bharatiya Nyaya Sanhita (BNS), 2023 [Sec 1–358] & IPC 1860: Mens Rea, General Exceptions, Offences Against Body & Property",
                    "topics": [
                        "Elements of Crime (Actus Reus & Mens Rea) & Common Intention (Sec 3(5) BNS / 34 IPC)",
                        "General Exceptions (Sec 14–44 BNS) & Right of Private Defence",
                        "Culpable Homicide vs Murder (Sec 100–103 BNS / Sec 299–302 IPC)",
                        "Offences Against Women & Organised Crime (Sec 63–99 & 111 BNS)",
                        "Theft, Snatching (Sec 304 BNS), Extortion, Robbery & Dacoity"
                    ],
                    "pyqs_years": ["LL.B Sem-3 Criminal Law (BNS/IPC) 2025", "PCS-J Criminal Law 2024"]
                },
                "🕌 Family Law-II (Muslim Law)": {
                    "units": "Sources of Muslim Law • Nikah & Mahr • Talaq & Dissolution of Muslim Marriages Act 1939 • Maintenance, Gift (Hiba), Will & Waqf",
                    "topics": [
                        "Essentials of Valid Nikah, Classification of Marriage (Sahih, Batil, Fasid)",
                        "Dower (Mahr): Prompt vs Deferred Dower & Widow's Right of Retention",
                        "Divorce in Muslim Law, Triple Talaq Judgment (Shayara Bano) & Sec 144 BNSS Maintenance",
                        "Hiba (Gift), Wasiyat (Will - 1/3rd Rule) & Waqf Administration"
                    ],
                    "pyqs_years": ["LL.B Sem-3 Muslim Law 2025", "LL.B Sem-3 Family Law-II 2024"]
                },
                "🧠 Jurisprudence": {
                    "units": "Schools of Jurisprudence (Analytical, Historical, Sociological, Natural) • Legal Rights & Duties • Ownership, Possession & Liability",
                    "topics": [
                        "Analytical Positivism: Austin's Command Theory, Kelsen's Grundnorm & Hart",
                        "Historical School (Savigny's Volksgeist) & Sociological School (Roscoe Pound)",
                        "Hohfeld's Analysis of Legal Rights & Correlatives",
                        "Possession vs Ownership & Corporate Legal Personality"
                    ],
                    "pyqs_years": ["LL.B Sem-3 Jurisprudence 2025", "CLAT PG Jurisprudence"]
                }
            },
            "Semester 4": {
                "🚔 Criminal Procedure (BNSS & CrPC)": {
                    "units": "Bharatiya Nagarik Suraksha Sanhita (BNSS), 2023 & CrPC 1973: FIR, Arrest, Investigation, Remand, Bail, Trial & Appeals",
                    "topics": [
                        "Zero FIR, e-FIR (Sec 173 BNSS / 154 CrPC) & Magisterial Cognizance",
                        "Arrest Without Warrant, Rights of Arrested Person & Police Remand (Sec 187 BNSS)",
                        "Regular Bail, Anticipatory Bail (Sec 482 BNSS / 438 CrPC) & Default Bail",
                        "Summary Trial, Warrant Trial, Charge Framing & Plea Bargaining"
                    ],
                    "pyqs_years": ["LL.B Sem-4 BNSS / CrPC 2025", "PCS-J Procedure Paper 2024"]
                },
                "🔍 Law of Evidence (BSA & IEA)": {
                    "units": "Bharatiya Sakshya Adhiniyam (BSA), 2023 & Indian Evidence Act 1872: Relevancy, Confession, Dying Declaration, Electronic Evidence & Burden of Proof",
                    "topics": [
                        "Res Gestae (Sec 4 BSA / Sec 6 IEA) & Identification Parade",
                        "Admissions vs Confessions & Confession to Police (Sec 23 BSA / 25–27 IEA)",
                        "Dying Declaration (Sec 26(a) BSA / Sec 32(1) IEA) & Pakala Narayana Swami Case",
                        "Admissibility of Electronic & Digital Records (Sec 61 & 63 BSA / 65B IEA)",
                        "Burden of Proof, Presumptions & Estoppel (Sec 121 BSA / 115 IEA)"
                    ],
                    "pyqs_years": ["LL.B Sem-4 Evidence (BSA/IEA) 2025", "AIBE Evidence Paper"]
                },
                "⚖️ Administrative Law": {
                    "units": "Separation of Powers • Rule of Law • Delegated Legislation • Principles of Natural Justice • Ombudsman (Lokpal)",
                    "topics": [
                        "Dicey's Rule of Law & Doctrine of Separation of Powers in India",
                        "Delegated Legislation: Constitutionality & Parliamentary/Judicial Control",
                        "Principles of Natural Justice: Nemo Judex in Causa Sua & Audi Alteram Partem",
                        "Administrative Discretion, Judicial Review & Doctrine of Proportionality"
                    ],
                    "pyqs_years": ["LL.B Sem-4 Administrative Law 2025"]
                }
            },
            "Semester 5 & 6": {
                "🏛️ Civil Procedure (CPC & Limitation)": {
                    "units": "Code of Civil Procedure 1908 (Sections 1–158 & Orders I–LI) • Limitation Act 1963",
                    "topics": [
                        "Res Sub Judice (Sec 10) & Constructive Res Judicata (Sec 11 CPC)",
                        "Institution of Suit, Summons, Pleadings & Rejection of Plaint (Order VII Rule 11)",
                        "Temporary Injunctions (Order XXXIX) & Execution of Decree (Order XXI)",
                        "Appeals, Reference, Review & Revision (Sec 96–115 CPC) & Limitation Act Sec 3–5"
                    ],
                    "pyqs_years": ["LL.B Final Year CPC 2025", "PCS-J Civil Procedure 2024"]
                },
                "🏢 Company Law, NI Act & ADR": {
                    "units": "Companies Act 2013 • Negotiable Instruments Act 1881 (Sec 138) • Arbitration & Conciliation Act 1996",
                    "topics": [
                        "Incorporation, Lifting of Corporate Veil & Indoor Management (Turquand Rule)",
                        "Dishonour of Cheque & Criminal Liability (Section 138–143A NI Act)",
                        "Arbitration Agreement (Sec 7), Interim Measures (Sec 9) & Setting Aside Award (Sec 34)"
                    ],
                    "pyqs_years": ["LL.B Final Year Corporate & ADR 2025", "AIBE XIX Official Paper"]
                }
            }
        }
    },
    "🩺 NEET": {
        "full_title": "NEET Medical Entrance (Biology • Chemistry • Physics)",
        "stage_label": "🎯 Select Syllabus Stage:",
        "semesters": {
            "Class 11 Syllabus": {
                "🧬 Zoology (Class 11)": {
                    "units": "Animal Kingdom • Biomolecules • Breathing, Circulation, Excretion • Neural & Chemical Coordination",
                    "topics": [
                        "Generation & Conduction of Nerve Impulse (Action Potential)",
                        "Sliding Filament Theory of Muscle Contraction",
                        "Cardiac Cycle, ECG Waves & Double Circulation",
                        "Endocrine Glands, Pituitary Hormones & Feedback Mechanism"
                    ],
                    "pyqs_years": ["NEET Class 11 Zoology PYQs (2018–2025)"]
                },
                "🌿 Botany (Class 11)": {
                    "units": "Cell Cycle & Division • Photosynthesis in Higher Plants • Cellular Respiration • Plant Growth Regulators",
                    "topics": [
                        "Mitosis vs Meiosis Phases & Crossing Over",
                        "Light Reaction: Z-Scheme & Cyclic vs Non-Cyclic Photophosphorylation",
                        "Calvin Cycle (C3) vs Hatch-Slack (C4) Pathway",
                        "Glycolysis, Krebs Cycle (TCA) & Chemiosmotic ATP Synthesis"
                    ],
                    "pyqs_years": ["NEET Class 11 Botany PYQs (2018–2025)"]
                },
                "🧪 Chemistry (Class 11)": {
                    "units": "Atomic Structure • Chemical Bonding • Thermodynamics • Equilibrium • General Organic Chemistry (GOC)",
                    "topics": [
                        "VSEPR Theory, Hybridization & Molecular Orbital Theory (MOT)",
                        "Thermodynamics: First Law, Enthalpy & Gibbs Free Energy",
                        "Ionic Equilibrium: Buffer Solutions, pH & Solubility Product",
                        "GOC: Inductive, Resonance, Hyperconjugation & Isomerism"
                    ],
                    "pyqs_years": ["NEET Class 11 Chemistry PYQs"]
                },
                "⚛️ Physics (Class 11)": {
                    "units": "Kinematics • Laws of Motion • Work, Energy & Power • Rotational Motion • Gravitation & Thermodynamics",
                    "topics": [
                        "Projectile Motion & Relative Velocity in 2D",
                        "Newton's Laws, Friction & Banking of Roads",
                        "Moment of Inertia, Torque & Rolling Motion",
                        "Gravitation: Escape Velocity, Orbital Velocity & Kepler's Laws"
                    ],
                    "pyqs_years": ["NEET Class 11 Physics PYQs"]
                }
            },
            "Class 12 Syllabus": {
                "🧬 Zoology (Class 12)": {
                    "units": "Human Reproduction • Reproductive Health • Evolution • Human Health & Disease • Biotechnology",
                    "topics": [
                        "Spermatogenesis vs Oogenesis & Menstrual Cycle Hormones",
                        "Immunity (Innate vs Acquired), AIDS, Cancer & Malaria Life Cycle",
                        "Biotechnology: PCR, Restriction Enzymes & Recombinant DNA"
                    ],
                    "pyqs_years": ["NEET Class 12 Zoology PYQs (2018–2025)"]
                },
                "🌿 Botany (Class 12)": {
                    "units": "Sexual Reproduction in Flowering Plants • Principles of Inheritance • Molecular Basis of Inheritance • Ecology",
                    "topics": [
                        "Double Fertilization & Embryo Sac Development in Angiosperms",
                        "Mendelian Dihybrid Cross, Linkage & Pedigree Analysis",
                        "DNA Replication, Transcription, Genetic Code & Lac Operon"
                    ],
                    "pyqs_years": ["NEET Class 12 Botany PYQs (2018–2025)"]
                },
                "🧪 Chemistry (Class 12)": {
                    "units": "Electrochemistry • Chemical Kinetics • Coordination Compounds • Haloalkanes, Alcohols, Aldehydes & Amines",
                    "topics": [
                        "Nernst Equation, Electrochemical Cells & Kohlrausch Law",
                        "Coordination Compounds, IUPAC Naming & Crystal Field Splitting",
                        "SN1 vs SN2 Mechanisms, Aldol Condensation & Cannizzaro Reaction"
                    ],
                    "pyqs_years": ["NEET Class 12 Chemistry PYQs"]
                },
                "⚛️ Physics (Class 12)": {
                    "units": "Electrostatics & Current • Magnetism & EMI • Ray & Wave Optics • Modern Physics & Semiconductors",
                    "topics": [
                        "Current Electricity: Kirchhoff's Laws, Wheatstone & Potentiometer",
                        "Ray Optics: Lens Maker Formula, Prism & Total Internal Reflection",
                        "Photoelectric Effect, Bohr Model & Semiconductor Logic Gates"
                    ],
                    "pyqs_years": ["NEET Class 12 Physics PYQs"]
                }
            },
            "Full Syllabus (Target)": {
                "🧬 Full Biology (Botany + Zoology)": {
                    "units": "Complete NCERT Class 11 + Class 12 High-Weightage NEET Units",
                    "topics": [
                        "Genetics & Molecular Biology Complete Master Revision",
                        "Human Physiology & Plant Physiology Integrated Topics",
                        "Ecology, Biotechnology & Cell Biology High-Yield NCERT Lines"
                    ],
                    "pyqs_years": ["NEET UG 2025 Official Paper", "NEET UG 2024 Official Paper", "NEET UG 2023 Official Paper"]
                },
                "🧪 Full Chemistry": {
                    "units": "Physical + Organic + Inorganic Complete NEET Syllabus",
                    "topics": [
                        "All Named Organic Reactions & Reagents Cheat-Sheet",
                        "Chemical Bonding, Coordination & Periodic Trends",
                        "Electrochemistry, Kinetics & Thermodynamics Formulas"
                    ],
                    "pyqs_years": ["NEET UG 2025 Chemistry", "NEET UG 2024 Chemistry"]
                },
                "⚛️ Full Physics": {
                    "units": "Mechanics + Electrodynamics + Optics + Modern Physics",
                    "topics": [
                        "Modern Physics, Semiconductors & Optics High-Scoring Numericals",
                        "Electrostatics, Current & Magnetism Complete Revision"
                    ],
                    "pyqs_years": ["NEET UG 2025 Physics", "NEET UG 2024 Physics"]
                }
            }
        }
    },
    "⚙️ JEE": {
        "full_title": "JEE Main & Advanced (Mathematics • Physics • Chemistry)",
        "stage_label": "🎯 Select Syllabus Stage:",
        "semesters": {
            "Class 11 Syllabus": {
                "📐 Mathematics (Class 11)": {
                    "units": "Trigonometry • Quadratic Equations & Complex Numbers • Permutations & Binomial • Conic Sections",
                    "topics": [
                        "Conic Sections: Parabola, Ellipse & Hyperbola Tangent Equations",
                        "Complex Numbers: De Moivre's Theorem, Geometry & Cube Roots of Unity",
                        "Permutations, Combinations & Binomial Theorem"
                    ],
                    "pyqs_years": ["JEE Main Class 11 Maths PYQs"]
                },
                "⚛️ Physics (Class 11)": {
                    "units": "Mechanics • Rotational Dynamics • Gravitation • SHM & Waves • Thermodynamics",
                    "topics": [
                        "Rotational Dynamics: Moment of Inertia, Torque & Pure Rolling",
                        "Simple Harmonic Motion (SHM) & Doppler Effect in Waves",
                        "Kinetic Theory of Gases & Carnot Engine Thermodynamics"
                    ],
                    "pyqs_years": ["JEE Main Class 11 Physics PYQs"]
                },
                "🧪 Chemistry (Class 11)": {
                    "units": "Atomic Structure • Chemical Bonding • GOC & Hydrocarbons • Equilibrium & Thermodynamics",
                    "topics": [
                        "Molecular Orbital Theory (MOT) & Hybridization",
                        "Ionic Equilibrium: Buffer, Hydrolysis & Solubility Product",
                        "GOC & Hydrocarbon Reaction Mechanisms"
                    ],
                    "pyqs_years": ["JEE Main Class 11 Chemistry PYQs"]
                }
            },
            "Class 12 Syllabus": {
                "📐 Mathematics (Class 12)": {
                    "units": "Differential & Integral Calculus • Differential Equations • Matrices & Determinants • Vectors & 3D",
                    "topics": [
                        "Definite Integration: King's Property, Leibnitz Rule & Area Under Curve",
                        "Matrices, Determinants & Cramer's Rule Consistency",
                        "Vectors & 3D Geometry: Shortest Distance Between Skew Lines"
                    ],
                    "pyqs_years": ["JEE Main & Adv Class 12 Maths PYQs"]
                },
                "⚛️ Physics (Class 12)": {
                    "units": "Electrostatics & Capacitors • Current & Magnetism • EMI & AC • Wave Optics & Modern Physics",
                    "topics": [
                        "Gauss Law, Potential & Capacitors with Dielectrics",
                        "Faraday's EMI, Lenz Law, LCR Circuits & Resonance",
                        "Young's Double Slit Experiment (YDSE) & de Broglie Wavelength"
                    ],
                    "pyqs_years": ["JEE Main & Adv Class 12 Physics PYQs"]
                },
                "🧪 Chemistry (Class 12)": {
                    "units": "Electrochemistry • Chemical Kinetics • Coordination Chemistry • Carbonyls & Biomolecules",
                    "topics": [
                        "Nernst Equation, Conductance & Faraday Electrolysis",
                        "First Order Kinetics & Arrhenius Activation Energy",
                        "Aldehydes, Ketones, Carboxylic Acids & Amines"
                    ],
                    "pyqs_years": ["JEE Main & Adv Class 12 Chemistry PYQs"]
                }
            },
            "Full Syllabus (Main + Adv)": {
                "📐 Full JEE Mathematics": {
                    "units": "Complete Calculus + Algebra + Coordinate + Vectors 3D",
                    "topics": ["Calculus Master Revision", "Matrices, Complex & Probability", "Conic Sections & 3D Geometry"],
                    "pyqs_years": ["JEE Main 2025 Shifts", "JEE Advanced 2024 Paper"]
                },
                "⚛️ Full JEE Physics": {
                    "units": "Complete Mechanics + Electrodynamics + Modern Physics",
                    "topics": ["Rotational + Electrostatics Combined Problems", "Optics & Modern Physics Rank Boosters"],
                    "pyqs_years": ["JEE Main 2025 Physics", "JEE Advanced 2024 Physics"]
                },
                "🧪 Full JEE Chemistry": {
                    "units": "Physical + Organic + Inorganic Complete Syllabus",
                    "topics": ["Organic Roadmaps & Multi-Step Conversions", "Coordination & Electrochemistry Numericals"],
                    "pyqs_years": ["JEE Main 2025 Chemistry", "JEE Advanced 2024 Chemistry"]
                }
            }
        }
    },
    "🏛️ UPSC": {
        "full_title": "UPSC Civil Services (Prelims GS • CSAT • Mains)",
        "stage_label": "🎯 Select Exam Stage:",
        "semesters": {
            "Prelims GS Paper-I": {
                "📜 Indian Polity": {
                    "units": "Constitutional Framework • Fundamental Rights • Parliament & Judiciary • Federalism & Panchayati Raj",
                    "topics": [
                        "Fundamental Rights (Art 14–32) & Basic Structure Evolution",
                        "Parliamentary Committees, Money Bill vs Financial Bill",
                        "President vs Governor & Panchayati Raj (73rd/74th Amendments)"
                    ],
                    "pyqs_years": ["UPSC CSE Prelims 2025", "UPSC CSE Prelims 2024", "UPSC CSE Prelims 2023"]
                },
                "🌍 Economy & Geography": {
                    "units": "RBI Monetary Policy • Budget & Fiscal Policy • Indian Monsoon & Geomorphology • Environment",
                    "topics": [
                        "RBI Monetary Policy: Repo Rate, CRR, SLR & Inflation Targeting",
                        "Indian Monsoon Mechanism: El Niño, La Niña & Indian Ocean Dipole",
                        "Protected Areas, National Parks & Climate Conventions"
                    ],
                    "pyqs_years": ["UPSC CSE Prelims 2025", "UPSC CSE Prelims 2024"]
                }
            },
            "Prelims CSAT Paper-II": {
                "🧠 Quantitative & Logical Reasoning": {
                    "units": "Number System • Percentage & Ratio • Reading Comprehension • Analytical Reasoning",
                    "topics": [
                        "Number System, Remainder Theorem & Divisibility Rules",
                        "Syllogisms, Seating Arrangement & Data Sufficiency",
                        "Reading Comprehension Inference & Assumption Techniques"
                    ],
                    "pyqs_years": ["UPSC CSAT 2025 Official", "UPSC CSAT 2024 Official"]
                }
            }
        }
    }
}

# ================= FRESH BENTO AURORA CSS =================
BENTO_AURORA_CSS = f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600;700&family=Kalam:wght@400;700&family=Patrick+Hand&display=swap');

    @keyframes meshFlow {{
        0% {{ background-position: 0% 50%; }}
        50% {{ background-position: 100% 50%; }}
        100% {{ background-position: 0% 50%; }}
    }}

    @keyframes cardEntrance {{
        0% {{ opacity: 0; transform: translateY(14px) scale(0.99); }}
        100% {{ opacity: 1; transform: translateY(0) scale(1); }}
    }}

    @keyframes statusPulse {{
        0%, 100% {{ opacity: 1; transform: scale(1); }}
        50% {{ opacity: 0.45; transform: scale(1.25); }}
    }}

    html, body, [class*="css"] {{
        font-family: 'Plus Jakarta Sans', sans-serif;
        scroll-behavior: smooth;
    }}
    code, pre {{
        font-family: 'JetBrains Mono', monospace !important;
    }}

    .stApp {{
        background-color: {active_theme['base']} !important;
        background-image: 
            linear-gradient(rgba(255, 255, 255, 0.025) 1px, transparent 1px),
            linear-gradient(90deg, rgba(255, 255, 255, 0.025) 1px, transparent 1px),
            radial-gradient(circle at 12% 10%, {active_theme['mesh1']} 0%, transparent 48%),
            radial-gradient(circle at 88% 20%, {active_theme['mesh2']} 0%, transparent 52%),
            radial-gradient(circle at 50% 95%, {active_theme['mesh1']} 0%, transparent 55%) !important;
        background-size: 36px 36px, 36px 36px, 200% 200%, 200% 200%, 200% 200% !important;
        animation: meshFlow 20s ease infinite !important;
        color: #F8FAFC;
    }}

    header[data-testid="stHeader"], footer, #MainMenu,
    .viewerBadge_container__1QSob, [data-testid="stStatusWidget"],
    .stDeployButton, div[data-testid="stToolbar"], div[data-testid="stDecoration"] {{
        display: none !important;
        visibility: hidden !important;
    }}

    .block-container {{
        padding-top: 0.65rem !important;
        padding-bottom: 3rem !important;
        max-width: 1080px !important;
        animation: cardEntrance 0.45s cubic-bezier(0.16, 1, 0.3, 1);
    }}

    .app-top-shell {{
        background: rgba(10, 14, 26, 0.82);
        backdrop-filter: blur(24px);
        border: 1px solid {active_theme['border']};
        border-radius: 20px;
        padding: 12px 20px;
        margin-bottom: 12px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 10px;
        box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45), 0 0 20px {active_theme['glow']};
    }}

    .live-dot {{
        height: 9px;
        width: 9px;
        background: #22C55E;
        border-radius: 50%;
        display: inline-block;
        box-shadow: 0 0 10px #22C55E;
        animation: statusPulse 2s infinite;
    }}

    .status-chip {{
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(255, 255, 255, 0.06);
        border: 1px solid {active_theme['border']};
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 11.5px;
        font-weight: 700;
        color: {active_theme['accent']};
    }}

    .bento-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
        gap: 10px;
        margin-bottom: 14px;
    }}
    .bento-tile {{
        background: {active_theme['card']};
        backdrop-filter: blur(20px);
        border: 1px solid rgba(255, 255, 255, 0.11);
        border-radius: 16px;
        padding: 11px 15px;
        transition: transform 0.25s ease, border-color 0.25s ease;
    }}
    .bento-tile:hover {{
        transform: translateY(-2px);
        border-color: {active_theme['accent']};
    }}
    .bento-label {{
        font-size: 10.5px;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        color: #94A3B8;
        font-weight: 700;
    }}
    .bento-val {{
        font-size: 14px;
        font-weight: 800;
        color: #F8FAFC;
        margin-top: 2px;
    }}

    .bento-card {{
        background: {active_theme['card']};
        backdrop-filter: blur(22px);
        border: 1px solid rgba(255, 255, 255, 0.13);
        border-radius: 18px;
        padding: 14px 18px;
        box-shadow: 0 10px 28px rgba(0, 0, 0, 0.35);
        transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
        animation: cardEntrance 0.4s cubic-bezier(0.16, 1, 0.3, 1);
    }}
    .bento-card:hover {{
        border-color: {active_theme['accent']};
        box-shadow: 0 14px 34px rgba(0, 0, 0, 0.45), 0 0 16px {active_theme['glow']};
    }}

    .predictor-q-card {{
        background: {active_theme['card']};
        backdrop-filter: blur(20px);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-left: 5px solid {active_theme['accent']};
        border-radius: 14px;
        padding: 13px 16px;
        margin-bottom: 10px;
        box-shadow: 0 8px 20px rgba(0,0,0,0.3);
        animation: cardEntrance 0.35s cubic-bezier(0.16, 1, 0.3, 1);
    }}
    .pred-badge {{
        background: {active_theme['glow']};
        border: 1px solid {active_theme['accent']};
        color: {active_theme['accent']};
        font-size: 11px;
        font-weight: 700;
        padding: 2px 9px;
        border-radius: 10px;
        display: inline-block;
        margin-bottom: 6px;
    }}

    .question-card {{
        background: {active_theme['card']};
        backdrop-filter: blur(20px);
        border: 1px solid rgba(255, 255, 255, 0.12);
        border-left: 5px solid {active_theme['accent']};
        border-radius: 15px;
        padding: 14px 18px;
        margin-bottom: 8px;
        box-shadow: 0 8px 22px rgba(0,0,0,0.3);
        animation: cardEntrance 0.35s cubic-bezier(0.16, 1, 0.3, 1);
    }}
    .question-header {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 6px;
        border-bottom: 1px solid rgba(255,255,255,0.08);
        padding-bottom: 4px;
    }}
    .q-number-tag {{
        background: {active_theme['glow']};
        border: 1px solid {active_theme['accent']};
        color: {active_theme['accent']};
        font-size: 11.5px;
        font-weight: 700;
        padding: 2px 10px;
        border-radius: 12px;
    }}
    .q-marks-tag {{
        font-size: 11px;
        color: #CBD5E1;
        font-family: 'JetBrains Mono', monospace;
    }}
    .q-text {{
        font-size: 15px;
        font-weight: 600;
        line-height: 1.5;
        color: #F8FAFC;
    }}

    div[data-testid="stRadio"] {{
        background: rgba(12, 18, 34, 0.72) !important;
        backdrop-filter: blur(18px) !important;
        border: 1px solid rgba(255, 255, 255, 0.12) !important;
        padding: 6px 12px !important;
        border-radius: 18px !important;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.28) !important;
        margin-bottom: 10px !important;
    }}

    .stButton>button {{
        background: linear-gradient(135deg, {active_theme['accent']} 0%, {active_theme['accent2']} 100%) !important;
        color: #FFFFFF !important;
        border: 1px solid rgba(255, 255, 255, 0.22) !important;
        border-radius: 13px !important;
        padding: 7px 16px !important;
        font-weight: 700 !important;
        font-size: 13px !important;
        transition: all 0.25s cubic-bezier(0.16, 1, 0.3, 1) !important;
        box-shadow: 0 6px 16px {active_theme['glow']} !important;
    }}
    .stButton>button:hover {{
        transform: translateY(-2px) scale(1.01) !important;
        box-shadow: 0 10px 24px {active_theme['glow']} !important;
    }}

    .flip-card-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
        gap: 16px;
        margin: 14px 0;
    }}
    .flip-card {{
        background-color: transparent;
        height: 195px;
        perspective: 1000px;
        cursor: pointer;
    }}
    .flip-card-inner {{
        position: relative;
        width: 100%;
        height: 100%;
        text-align: center;
        transition: transform 0.6s cubic-bezier(0.16, 1, 0.3, 1);
        transform-style: preserve-3d;
        border-radius: 18px;
    }}
    .flip-card:hover .flip-card-inner, .flip-card:active .flip-card-inner {{
        transform: rotateY(180deg);
    }}
    .flip-card-front, .flip-card-back {{
        position: absolute;
        width: 100%;
        height: 100%;
        -webkit-backface-visibility: hidden;
        backface-visibility: hidden;
        border-radius: 18px;
        padding: 18px;
        box-sizing: border-box;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        box-shadow: 0 10px 26px rgba(0,0,0,0.4);
    }}
    .flip-card-front {{
        background: {active_theme['card']};
        backdrop-filter: blur(20px);
        border: 1.5px solid {active_theme['border']};
        color: #F8FAFC;
    }}
    .flip-card-back {{
        background: linear-gradient(135deg, {active_theme['mesh1']} 0%, {active_theme['mesh2']} 100%);
        border: 2px solid {active_theme['accent']};
        color: #FFFFFF;
        transform: rotateY(180deg);
    }}

    .register-outer-center {{
        display: flex;
        justify-content: center;
        align-items: center;
        width: 100%;
        margin-top: 8px;
        margin-bottom: 12px;
        animation: cardEntrance 0.45s cubic-bezier(0.16, 1, 0.3, 1);
    }}

    .real-notebook-sheet {{
        background-color: #fbfbf8 !important;
        background-image: 
            linear-gradient(90deg, transparent 36px, #ef4444 36px, #ef4444 37.5px, transparent 37.5px),
            linear-gradient(#e2e8f0 1px, transparent 1px) !important;
        background-size: 100% 100%, 100% 23px !important;
        border-radius: 14px !important;
        padding: 20px 18px 18px 46px !important;
        border: 2px solid #cbd5e1 !important;
        box-shadow: 0 14px 36px rgba(0, 0, 0, 0.55) !important;
        width: 100% !important;
        max-width: 650px !important;
        height: auto !important;
        overflow: visible !important;
        box-sizing: border-box !important;
        font-family: 'Patrick Hand', 'Kalam', cursive !important;
        color: #1e3a8a !important;
        font-size: 15px !important;
        line-height: 23px !important;
        position: relative !important;
    }}

    .real-notebook-sheet::before {{
        content: '' !important;
        position: absolute !important;
        top: 12px !important;
        left: 10px !important;
        width: 10px !important;
        height: 94% !important;
        background-image: radial-gradient(circle, #94a3b8 3px, transparent 4px) !important;
        background-size: 10px 23px !important;
        background-repeat: repeat-y !important;
    }}

    .nb-title-h1 {{
        font-family: 'Kalam', cursive !important;
        font-size: 18px !important;
        font-weight: 700 !important;
        color: #1e1b4b !important;
        background: #fdf2f8 !important;
        padding: 2px 10px !important;
        border-radius: 6px !important;
        display: inline-block !important;
        border-bottom: 2px dashed #ec4899 !important;
        margin-top: 2px !important;
        margin-bottom: 4px !important;
        line-height: 24px !important;
    }}

    .nb-subhead {{
        font-weight: 700 !important;
        color: #0369a1 !important;
        font-size: 15px !important;
        text-decoration: underline !important;
        margin-top: 6px !important;
        display: block !important;
    }}

    .table-container {{
        width: 100% !important;
        margin: 6px 0 !important;
        box-sizing: border-box !important;
    }}

    .nb-table {{
        border-collapse: collapse !important;
        table-layout: fixed !important;
        width: 100% !important;
        font-family: 'Patrick Hand', cursive !important;
        font-size: 13.5px !important;
        line-height: 18px !important;
        background: #ffffff !important;
        border: 1.5px solid #1e3a8a !important;
        box-sizing: border-box !important;
    }}
    .nb-table th, .nb-table td {{
        border: 1px solid #1e3a8a !important;
        padding: 5px 8px !important;
        text-align: left !important;
        vertical-align: top !important;
        word-break: normal !important;
        overflow-wrap: break-word !important;
    }}
    .nb-table th:nth-child(1), .nb-table td:nth-child(1) {{ width: 28% !important; font-weight: 700 !important; }}
    .nb-table th:nth-child(2), .nb-table td:nth-child(2) {{ width: 32% !important; }}
    .nb-table th:nth-child(3), .nb-table td:nth-child(3) {{ width: 40% !important; }}
    .nb-table th {{
        background: #e0f2fe !important;
        color: #0369a1 !important;
        font-weight: 700 !important;
        text-align: center !important;
    }}

    .nb-keypoints-box {{
        border: 1.5px dashed #16a34a !important;
        background: #f0fdf4 !important;
        border-radius: 8px !important;
        padding: 6px 10px !important;
        margin-top: 6px !important;
        color: #14532d !important;
        font-size: 13.5px !important;
        line-height: 19px !important;
    }}

    .inapp-paper-booklet {{
        background: #FDFBF7;
        color: #1E293B;
        border: 2px solid {active_theme['accent']};
        border-radius: 16px;
        padding: 18px 22px;
        margin: 10px 0;
        box-shadow: 0 12px 30px rgba(0,0,0,0.5);
    }}
</style>
"""
st.markdown(BENTO_AURORA_CSS, unsafe_allow_html=True)

# ================= SIDEBAR & AI ENGINE CONFIG =================
with st.sidebar:
    st.subheader("⚡ AI Engine & Always-On")
    ai_choice = st.radio("Active Engine:", ["⚡ Groq LPU (Ultra Fast)", "Google Gemini"], index=0)

    if ai_choice == "⚡ Groq LPU (Ultra Fast)":
        if not groq_key:
            groq_key = st.text_input("Groq API Key:", type="password", placeholder="gsk_...")
        if groq_key:
            st.success("● Groq LPU Active")
        else:
            st.warning("⚠️ Sidebar mein Groq API Key daalein")
    else:
        if not gemini_key:
            gemini_key = st.text_input("Gemini API Key:", type="password")
        if gemini_key:
            genai.configure(api_key=gemini_key)
            st.success("● Gemini Multimodal Active")

    st.divider()
    st.subheader("🟢 Anti-Sleep Status")
    st.success("● Browser Heartbeat Active (2.5m)")
    if app_public_url:
        st.success("● 24/7 Server Ping Active")
    else:
        st.caption("24/7 cloud wakefulness ke liye Streamlit Secrets mein `APP_URL` add karein.")

    st.divider()
    st.subheader("📧 Auto-Email SMTP")
    if gmail_app_password:
        st.success(f"● Connected ({ADMIN_EMAIL})")
    else:
        manual_pwd = st.text_input("Gmail App Password (16-digit):", type="password", placeholder="xxxx xxxx xxxx xxxx")
        if manual_pwd:
            st.session_state["manual_gmail_pwd"] = manual_pwd
            st.success("● Auto-SMTP Active")

    if st.button("⭐ Rate & Give Feedback", key="sidebar_fb_btn", use_container_width=True):
        open_feedback_popup_dialog()
    st.caption(f"📧 Contact: **{ADMIN_EMAIL}**")
    st.caption("⚡ Developer: **Harsh Raj Soni**")

# ================= DYNAMIC MODEL AUTO-DISCOVERY ENGINE =================
def get_working_groq_models(client):
    preferred = [
        "openai/gpt-oss-120b",
        "llama-3.3-70b-versatile",
        "qwen/qwen3-32b",
        "openai/gpt-oss-20b",
        "llama-3.1-8b-instant",
        "gemma2-9b-it",
        "llama3-70b-8192",
        "llama3-8b-8192",
        "mixtral-8x7b-32768"
    ]
    try:
        live_list = [
            m.id for m in client.models.list().data
            if not any(skip in m.id.lower() for skip in ["whisper", "tts", "guard", "vision", "embed", "playai"])
        ]
        if not live_list:
            return preferred
        ordered = [m for m in preferred if m in live_list]
        for m in live_list:
            if m not in ordered:
                ordered.append(m)
        return ordered
    except Exception:
        return preferred

def execute_ai_query(system_role, user_prompt, max_budget=2600, image_input=None):
    safe_tokens = min(max_budget, 3200)

    if image_input and gemini_key:
        try:
            genai.configure(api_key=gemini_key)
            model = genai.GenerativeModel("models/gemini-2.0-flash")
            response = model.generate_content([system_role + "\n\n" + user_prompt, image_input])
            if response and response.text:
                return response.text.strip()
        except Exception as e:
            return "API_ERROR: Gemini Vision Error: " + str(e)

    if "Groq" in ai_choice and groq_key:
        client = Groq(api_key=groq_key)
        candidate_models = get_working_groq_models(client)
        last_err = ""
        for model_id in candidate_models:
            try:
                completion = client.chat.completions.create(
                    model=model_id,
                    messages=[
                        {"role": "system", "content": system_role},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=0.35,
                    frequency_penalty=0.65,
                    presence_penalty=0.55,
                    max_tokens=safe_tokens
                )
                res_text = completion.choices[0].message.content.strip()
                if res_text:
                    res_text = re.sub(r"<think>.*?</think>", "", res_text, flags=re.DOTALL).strip()
                    return res_text
            except Exception as e:
                last_err = str(e)
                continue

        if gemini_key:
            try:
                genai.configure(api_key=gemini_key)
                model = genai.GenerativeModel("models/gemini-2.0-flash")
                res = model.generate_content(system_role + "\n\n" + user_prompt)
                if res and res.text:
                    return res.text.strip()
            except Exception:
                pass
        return "API_ERROR: " + str(last_err)

    elif gemini_key:
        try:
            genai.configure(api_key=gemini_key)
            model = genai.GenerativeModel("models/gemini-2.0-flash")
            response = model.generate_content(system_role + "\n\n" + user_prompt)
            if response and response.text:
                return response.text.strip()
        except Exception as e:
            return "API_ERROR: " + str(e)

    return "API_ERROR: Pehle left sidebar khol kar apni Groq ya Gemini API Key enter karein."

# ================= TABLE CELL TRIMMER =================
def sanitize_sheet_html(html_str):
    def trim_td(match):
        content = match.group(1).strip()
        if len(content) > 95:
            content = content[:90].rsplit(" ", 1)[0] + " etc."
        return f"<td>{content}</td>"

    html_str = re.sub(r"<td>(.*?)</td>", trim_td, html_str, flags=re.DOTALL)
    open_divs = html_str.count("<div")
    close_divs = html_str.count("</div>")
    if open_divs > close_divs:
        html_str += "</div>" * (open_divs - close_divs)
    if "<table" in html_str and "</table" not in html_str:
        html_str += "</table>"
    return clean_html(html_str)

def generate_multi_sheets_html(topic, subject_name, course_title, semester_name, notes_lang):
    last_ai_ctx = st.session_state.ai_memory.get(course_title, {}).get("last_summary", "Fresh session.")

    system_role = (
        f"You are an elite professor for {course_title} — {semester_name} ({subject_name}). "
        f"Strictly tailor content to {semester_name} level and syllabus. "
        f"Student Memory: {last_ai_ctx}. "
        "Output EXACTLY 3 COMPACT LECTURE SHEETS separated strictly by '===SHEET_SPLIT==='. "
        "STRICT TABLE RULE: Every <td> cell in the table MUST contain AT MOST 6 to 10 words! "
        "NEVER list more than 3 article or section numbers in a table cell. "
        "Keep each sheet crisp (under 90 words total) so it looks like a neat single notebook card. "
        "Start each sheet directly with <div class='register-outer-center'>."
    )
    user_prompt = (
        f"Create 3 neat single-page lecture sheets for '{topic}' under {course_title} ({semester_name} -> {subject_name}) in {notes_lang}.\n"
        "Separate sheets strictly with ===SHEET_SPLIT===.\n\n"
        "TEMPLATE FOR EACH SHEET:\n"
        "<div class=\"register-outer-center\">\n"
        "<div class=\"real-notebook-sheet\">\n"
        "<div class=\"nb-title-h1\">" + topic + " [Page X]</div>\n"
        "<div style=\"font-size:11px; color:#64748b; margin-bottom:4px;\">" + semester_name + " • " + subject_name + "</div>\n"
        "<span class=\"nb-subhead\">1. Core Concept :</span>\n"
        "<p style=\"margin: 2px 0 4px 0;\">[1-2 clear sentences in " + notes_lang + "]</p>\n"
        "<span class=\"nb-subhead\">2. Key Matrix (Max 8 words per cell) :</span>\n"
        "<div class=\"table-container\">\n"
        "<table class=\"nb-table\">\n"
        "<tr><th>Category</th><th>Rule / Section</th><th>Key Example</th></tr>\n"
        "<tr><td>Type 1</td><td>Simple / Sec A</td><td>2-3 examples only</td></tr>\n"
        "<tr><td>Type 2</td><td>Special / Sec B</td><td>2-3 examples only</td></tr>\n"
        "</table>\n"
        "</div>\n"
        "<span class=\"nb-subhead\">3. Essential Points :</span>\n"
        "<p style=\"margin: 2px 0 4px 0;\">\n"
        "• Point 1: Crisp working step or legal ingredient<br>\n"
        "• Point 2: Practical application / case law\n"
        "</p>\n"
        "<div class=\"nb-keypoints-box\">\n"
        "<b>✳ Golden Exam Trick :</b><br>\n"
        "• 1 high-yield exam takeaway or shortcut\n"
        "</div>\n"
        "</div>\n"
        "</div>"
    )
    raw_res = execute_ai_query(system_role, user_prompt, max_budget=2000)
    if raw_res.startswith("API_ERROR:"):
        st.error(raw_res)
        return []

    clean_text = raw_res.replace("```html", "").replace("```HTML", "").replace("```", "").strip()
    clean_text = re.sub(r"^`+|`+$", "", clean_text)

    raw_sheets = [s.strip() for s in clean_text.split("===SHEET_SPLIT===") if s.strip()]

    if len(raw_sheets) == 1:
        if clean_text.count('class="register-outer-center"') > 1:
            parts = re.split(r'(?=<div\s+class=["\']register-outer-center["\']\s*>)', clean_text)
            raw_sheets = [p.strip() for p in parts if p.strip()]
        elif clean_text.count('class="real-notebook-sheet"') > 1:
            parts = re.split(r'(?=<div\s+class=["\']real-notebook-sheet["\']\s*>)', clean_text)
            raw_sheets = [f'<div class="register-outer-center">{p.strip()}</div>' for p in parts if p.strip() and "real-notebook-sheet" in p]

    sanitized_sheets = [sanitize_sheet_html(s) for s in raw_sheets]

    if course_title not in st.session_state.ai_memory:
        st.session_state.ai_memory[course_title] = {}
    st.session_state.ai_memory[course_title]["last_topic"] = topic
    st.session_state.ai_memory[course_title]["last_summary"] = f"Studied {topic} in {semester_name} ({subject_name})"
    save_user_memory()

    return sanitized_sheets if sanitized_sheets else [sanitize_sheet_html(clean_text)]

# ================= EXAM PREDICTOR & PASSING STRATEGY ENGINE (DEDUPLICATED & GUARANTEED NON-EMPTY) =================
def generate_exam_predictor_blueprint(course_title, semester_name, subject_name, units_str, goal_mode, prep_days):
    # Generate Roadmap, Scoring Units, and Hacks FIRST so they are NEVER cut off!
    sys_prompt = (
        f"You are the Chief Paper Setter & Academic Strategist for {course_title} ({semester_name} - {subject_name}). "
        f"Full Syllabus Units: {units_str}. "
        f"Student Goal: {goal_mode} in {prep_days} Days. "
        "CRITICAL RULE: Output ALL 4 sections below in exact order. Every single question MUST cover a DIFFERENT unit/topic — NEVER repeat a question!\n\n"
        "===SCORING_UNITS===\n"
        "• [Unit/Topic 1]: [Why it is high-scoring + expected marks weightage]\n"
        "• [Unit/Topic 2]: [Why it is high-scoring + expected marks weightage]\n"
        "• [Unit/Topic 3]: [Why it is high-scoring + expected marks weightage]\n\n"
        "===DAY_PLAN===\n"
        f"• Day 1–2: [Specific units & core concepts to master]\n"
        f"• Day 3–5: [Practice programs/numericals/case laws & past papers]\n"
        f"• Final Days (up to Day {prep_days}): [Rapid revision of formulas, sections & mock paper]\n\n"
        "===EXAM_HACKS===\n"
        "• [Hack 1: Answer presentation / diagram / syntax tip]\n"
        "• [Hack 2: Time management & question selection strategy]\n"
        "• [Hack 3: High-marks keywords, Bare Act sections or code dry-run tip]\n\n"
        "===PREDICTED_QS===\n"
        "Output EXACTLY 7 DISTINCT questions covering DIFFERENT topics from the syllabus (NO DUPLICATES):\n"
        "===Q_ITEM===\n"
        "TYPE: [Theory (10 Marks) / Short Note (5 Marks) / Programming / Numerical / Case Law]\n"
        "PROB: [95% Very High / 90% Most Repeated]\n"
        "QUESTION: [Unique expected exam question #1]\n"
        "HINT: [Crisp 2-line model answer structure, code logic, formula, or Bare Act section]\n"
        "===END_Q===\n"
        "(Repeat ===Q_ITEM=== for Q.2, Q.3, Q.4, Q.5, Q.6, and Q.7 on 7 DIFFERENT topics, then STOP)"
    )
    user_prompt = f"Generate the complete Exam Predictor & Passing Strategy for {semester_name} {subject_name} ({course_title}), Goal: {goal_mode}, Duration: {prep_days} days. Ensure 7 completely different questions across all units."
    raw = execute_ai_query(sys_prompt, user_prompt, max_budget=2600)
    if raw.startswith("API_ERROR:"):
        st.error(raw)
        return None

    def extract_sec(start_tok, end_tok=None):
        if start_tok not in raw:
            return ""
        part = raw.split(start_tok, 1)[1]
        if end_tok and end_tok in part:
            part = part.split(end_tok, 1)[0]
        return part.strip()

    scoring_units = extract_sec("===SCORING_UNITS===", "===DAY_PLAN===")
    day_plan = extract_sec("===DAY_PLAN===", "===EXAM_HACKS===")
    exam_hacks = extract_sec("===EXAM_HACKS===", "===PREDICTED_QS===")
    pred_qs_raw = extract_sec("===PREDICTED_QS===")

    # Deduplicate and cap at 7 unique questions
    parsed_qs = []
    seen_q_norms = set()
    for q_blk in pred_qs_raw.split("===Q_ITEM==="):
        if len(parsed_qs) >= 7:
            break
        q_blk = q_blk.split("===END_Q===")[0].strip()
        if not q_blk or "QUESTION:" not in q_blk:
            continue
        t_m = re.search(r"TYPE:\s*(.+)", q_blk)
        p_m = re.search(r"PROB:\s*(.+)", q_blk)
        q_m = re.search(r"QUESTION:\s*(.+?)(?=\n\s*HINT:|\nHINT:|$)", q_blk, re.DOTALL)
        h_m = re.search(r"HINT:\s*(.+)", q_blk, re.DOTALL)
        if q_m:
            q_clean = q_m.group(1).strip()
            q_norm = re.sub(r"[^a-z0-9]", "", q_clean.lower())
            if not q_norm or q_norm in seen_q_norms:
                continue
            seen_q_norms.add(q_norm)
            parsed_qs.append({
                "type": t_m.group(1).strip() if t_m else "Expected Exam Question",
                "prob": p_m.group(1).strip() if p_m else "High Probability",
                "question": q_clean,
                "hint": h_m.group(1).strip() if h_m else "Write definition, syntax/diagram/table, and example."
            })

    # Guaranteed non-empty fallbacks so cards are never blank
    if not scoring_units:
        scoring_units = f"• **Core Foundational Units ({subject_name}):** Cover the first 3 units of {semester_name} thoroughly—they carry 60%+ weightage and direct long-answer questions.\n• **Definitions & Comparison Tables:** High-scoring 5-mark short notes appear directly from core differences and properties."
    if not day_plan:
        day_plan = f"• **Phase 1 (Days 1–{max(1, prep_days//2)}):** Master high-weightage units of {subject_name} and practice core examples/diagrams.\n• **Phase 2 (Remaining Days):** Solve past year papers, revise comparison tables, and attempt 1 full timed mock test."
    if not exam_hacks:
        exam_hacks = "• **Structured Answers:** Always start long answers with a crisp definition, followed by a comparison table or block diagram.\n• **Examples & Edge Cases:** Include a dry-run example, formula derivation, or landmark case/section to secure full marks."

    return {
        "scoring_units": scoring_units,
        "questions": parsed_qs,
        "day_plan": day_plan,
        "exam_hacks": exam_hacks
    }

# ================= 3D FLASHCARDS GENERATOR =================
def generate_3d_flashcards(topic, subject_name, course_title, semester_name):
    sys_p = (
        f"You are a memory coach for {course_title} ({semester_name}). Generate 6 distinct active-recall flashcards for '{topic}' ({subject_name}). "
        "Use ONLY this strict format for each card:\n"
        "===CARD===\n"
        "FRONT: [Short Question, Section Number, Formula Name, or Term - max 12 words]\n"
        "BACK: [Crisp Answer, Trick, Case Law, or Formula - max 22 words]\n"
        "===END==="
    )
    raw = execute_ai_query(sys_p, f"Create 6 unique flashcards for {topic} ({semester_name})", max_budget=1500)
    cards = []
    seen = set()
    for blk in raw.split("===CARD==="):
        if len(cards) >= 6:
            break
        blk = blk.split("===END===")[0].strip()
        f_m = re.search(r"FRONT:\s*(.+)", blk)
        b_m = re.search(r"BACK:\s*(.+)", blk, re.DOTALL)
        if f_m and b_m:
            fr = f_m.group(1).strip()
            norm = re.sub(r"[^a-z0-9]", "", fr.lower())
            if norm not in seen:
                seen.add(norm)
                cards.append({
                    "front": fr,
                    "back": b_m.group(1).strip()
                })
    return cards

# ================= BULLETPROOF MCQ BLOCK PARSER (WITH DEDUPLICATION) =================
def parse_mcq_blocks(raw_text, default_tag="Official Set", max_items=20):
    if not raw_text or raw_text.startswith("API_ERROR:"):
        return []

    questions = []
    seen_q = set()
    blocks = raw_text.split("===Q_START===")
    for blk in blocks:
        if len(questions) >= max_items:
            break
        blk = blk.split("===Q_END===")[0].strip()
        if not blk or ("Q:" not in blk and "A:" not in blk):
            continue

        tag_m = re.search(r"TAG:\s*(.+)", blk)
        q_m = re.search(r"Q:\s*(.+?)(?=\n\s*A:|\nA:)", blk, re.DOTALL)
        a_m = re.search(r"(?:^|\n)\s*A:\s*(.+)", blk)
        b_m = re.search(r"(?:^|\n)\s*B:\s*(.+)", blk)
        c_m = re.search(r"(?:^|\n)\s*C:\s*(.+)", blk)
        d_m = re.search(r"(?:^|\n)\s*D:\s*(.+)", blk)
        ans_m = re.search(r"(?:^|\n)\s*ANS:\s*([A-Da-d])", blk)
        exp_m = re.search(r"(?:^|\n)\s*EXP:\s*(.+)", blk, re.DOTALL)

        if q_m and a_m and b_m and c_m and d_m:
            q_txt = q_m.group(1).strip()
            q_norm = re.sub(r"[^a-z0-9]", "", q_txt.lower())
            if not q_norm or q_norm in seen_q:
                continue
            seen_q.add(q_norm)

            opt_a = "A. " + re.sub(r"^[A-Da-d][\.\)]\s*", "", a_m.group(1).strip())
            opt_b = "B. " + re.sub(r"^[A-Da-d][\.\)]\s*", "", b_m.group(1).strip())
            opt_c = "C. " + re.sub(r"^[A-Da-d][\.\)]\s*", "", c_m.group(1).strip())
            opt_d = "D. " + re.sub(r"^[A-Da-d][\.\)]\s*", "", d_m.group(1).strip())
            opts = [opt_a, opt_b, opt_c, opt_d]

            ans_letter = ans_m.group(1).upper() if ans_m else "A"
            ans_map = {"A": opt_a, "B": opt_b, "C": opt_c, "D": opt_d}
            correct_opt = ans_map.get(ans_letter, opt_a)

            exp_txt = exp_m.group(1).strip() if exp_m else "Standard statutory / conceptual rule applies."
            tag_txt = tag_m.group(1).strip() if tag_m else default_tag

            questions.append({
                "q_no": len(questions) + 1,
                "year_tag": tag_txt,
                "question": q_txt,
                "options": opts,
                "correct_option": correct_opt,
                "explanation": exp_txt
            })

    return questions

def generate_batch_questions(topic, course_title, semester_name, subject_name, count=15, batch_num=1, is_pyq=False, pyq_year=""):
    law_context = ""
    if "Law" in course_title:
        law_context = "Include exact Indian Bare Act Section numbers (BNS/BNSS/BSA 2023 & IPC/CrPC), Articles, and Landmark SC judgments."

    if is_pyq:
        tag_label = f"{pyq_year} • {semester_name}"
        mode_desc = f"STRICTLY OUTPUT {count} DIFFERENT REAL VERBATIM QUESTIONS FROM OFFICIAL {pyq_year} ({course_title} - {semester_name}). {law_context}"
    else:
        tag_label = f"{semester_name} • Batch-{batch_num}"
        sub_focus = [
            "Core Concepts, Direct Sections & Formulas",
            "Practical Case / Numerical / Output Tracing",
            "Assertion-Reason & Statement Analysis",
            "Landmark Cases / Standard Textbook Exceptions",
            "University / Entrance Rank-Decider Questions"
        ][(batch_num - 1) % 5]
        mode_desc = f"Strictly calibrated to {semester_name} difficulty. Focus: {sub_focus}. {law_context}"

    sys_prompt = (
        f"You are Chief Examiner for {course_title} ({semester_name}). Generate EXACTLY {count} DISTINCT MCQs using ONLY this block format (NO duplicate questions):\n\n"
        "===Q_START===\n"
        f"TAG: {tag_label}\n"
        "Q: [Concise unique question statement]\n"
        "A: [Option A]\n"
        "B: [Option B]\n"
        "C: [Option C]\n"
        "D: [Option D]\n"
        "ANS: [Single letter A, B, C, or D]\n"
        "EXP: [1-line explanation]\n"
        "===Q_END==="
    )

    user_prompt = f"Output {count} completely distinct MCQs for '{topic}' in {subject_name} ({course_title} - {semester_name}). {mode_desc}"
    raw_res = execute_ai_query(sys_prompt, user_prompt, max_budget=3000)
    if raw_res.startswith("API_ERROR:"):
        st.error(raw_res)
        return []

    return parse_mcq_blocks(raw_res, default_tag=tag_label, max_items=count)

def generate_90_100_dpp_marathon(topic, course_title, semester_name, subject_name, target_count=90):
    all_questions = []
    seen_global = set()
    batch_size = 15
    total_batches = (target_count + batch_size - 1) // batch_size

    progress_bar = st.progress(0, text=f"Initializing {target_count}-Question DPP Engine for {semester_name}...")
    status_box = st.empty()

    for b in range(1, total_batches + 1):
        status_box.info(f"⚡ Compiling {semester_name} DPP Batch {b}/{total_batches} ({len(all_questions)}/{target_count} Ready)...")
        batch_qs = generate_batch_questions(
            topic, course_title, semester_name, subject_name, count=batch_size, batch_num=b, is_pyq=False
        )
        if batch_qs:
            for q in batch_qs:
                norm = re.sub(r"[^a-z0-9]", "", q["question"].lower())
                if norm not in seen_global:
                    seen_global.add(norm)
                    q["q_no"] = len(all_questions) + 1
                    all_questions.append(q)
        else:
            break
        progress_bar.progress(min(b / total_batches, 1.0), text=f"Loaded {len(all_questions)} Unique Questions...")

    progress_bar.empty()
    status_box.empty()
    return all_questions

# ================= 0. WELCOME / LAUNCH SCREEN =================
if not st.session_state.system_booted:
    st.markdown(clean_html(f"""
    <div style="display:flex; flex-direction:column; align-items:center; justify-content:center; min-height:70vh; text-align:center;">
        <div class="app-top-shell" style="max-width:480px; justify-content:center; margin-bottom:20px;">
            <span class="live-dot"></span>
            <span style="font-size:13px; font-weight:700; color:{active_theme['accent']};">Always-On Semester & Entrance Learning App</span>
        </div>
        <div style="font-size:38px; font-weight:800; color:#FFFFFF; letter-spacing:-0.8px; margin-bottom:8px;">
            Harsh's Lex & Tech Suite
        </div>
        <div style="font-size:15px; color:#CBD5E1; margin-bottom:24px;">
            💻 BCA (Sem 1–6) • ⚖️ Law (Sem 1–6) • 🩺 NEET • ⚙️ JEE • 🏛️ UPSC — By <b>Harsh Raj Soni</b>
        </div>
        <div class="bento-card" style="max-width:580px; width:100%; text-align:left; font-size:13.5px; color:#E2E8F0; line-height:1.7; margin-bottom:26px;">
            <div style="color:{active_theme['accent']}; font-weight:700; font-size:14.5px; margin-bottom:6px;">🚀 App Capabilities:</div>
            <div>• 🔮 <b>Exam Predictor & Passing Strategy:</b> Top 7 unique expected questions, 80/20 scoring units & study roadmap</div>
            <div>• 📅 <b>Semester-Wise Engine:</b> Choose Semester 1 to 6 for BCA & Law (or Class 11/12 Target for NEET/JEE)</div>
            <div>• 🃏 <b>3D Flip Flashcards, Notes Register, 90–100 Qs DPP & In-App PYQs</b></div>
        </div>
    </div>
    """), unsafe_allow_html=True)

    c1, c2, c3 = st.columns([1, 1.2, 1])
    with c2:
        if st.button("🚀 Open App", use_container_width=True):
            st.session_state.system_booted = True
            st.rerun()

else:
    if st.session_state.trigger_feedback_modal and not st.session_state.feedback_popup_shown:
        st.session_state.trigger_feedback_modal = False
        open_feedback_popup_dialog()

    # ================= TOP APP BAR =================
    student_xp = st.session_state.get("xp_points", 150)
    student_rank = get_student_rank(student_xp)
    streak = st.session_state.get("streak_days", 4)

    top_c1, top_c2 = st.columns([4.2, 1])
    with top_c1:
        st.markdown(clean_html(f"""
        <div class="app-top-shell">
            <div style="display:flex; align-items:center; gap:10px;">
                <span class="live-dot"></span>
                <span style="font-size:16.5px; font-weight:800; color:#FFFFFF;">⚖️ Harsh's Lex & Tech Suite</span>
            </div>
            <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
                <span class="status-chip">🟢 Always-On</span>
                <span class="status-chip">🔥 {streak}d Streak</span>
                <span class="status-chip">⚡ {student_xp} XP • {student_rank}</span>
            </div>
        </div>
        """), unsafe_allow_html=True)
    with top_c2:
        st.write("")
        if st.button("⭐ Rate App", key="top_rate_btn", use_container_width=True):
            open_feedback_popup_dialog()

    # ================= 3-COLUMN APP DECK: COURSE -> SEMESTER -> SUBJECT =================
    course_list = list(COURSE_DATABASE.keys())
    if st.session_state.current_course not in course_list:
        st.session_state.current_course = course_list[0]

    deck_c1, deck_c2, deck_c3 = st.columns([1, 1.1, 1.3])
    with deck_c1:
        chosen_course = st.selectbox(
            "🎓 1. Select Course:",
            options=course_list,
            index=course_list.index(st.session_state.current_course)
        )
        if chosen_course != st.session_state.current_course:
            st.session_state.current_course = chosen_course
            first_sem = list(COURSE_DATABASE[chosen_course]["semesters"].keys())[0]
            st.session_state.current_semester = first_sem
            st.session_state.current_subject = list(COURSE_DATABASE[chosen_course]["semesters"][first_sem].keys())[0]
            st.session_state.generated_gallery_sheets = []
            st.session_state.flashcards_data = []
            st.session_state.predictor_result = None
            st.session_state.dpp_questions = []
            st.session_state.pyq_questions = []
            save_user_memory()
            st.rerun()

    active_course_data = COURSE_DATABASE[st.session_state.current_course]
    available_semesters = list(active_course_data["semesters"].keys())
    if st.session_state.current_semester not in available_semesters:
        st.session_state.current_semester = available_semesters[0]

    with deck_c2:
        chosen_sem = st.selectbox(
            active_course_data.get("stage_label", "📅 2. Select Semester:"),
            options=available_semesters,
            index=available_semesters.index(st.session_state.current_semester)
        )
        if chosen_sem != st.session_state.current_semester:
            st.session_state.current_semester = chosen_sem
            st.session_state.current_subject = list(active_course_data["semesters"][chosen_sem].keys())[0]
            st.session_state.generated_gallery_sheets = []
            st.session_state.flashcards_data = []
            st.session_state.predictor_result = None
            st.session_state.dpp_questions = []
            st.session_state.pyq_questions = []
            save_user_memory()
            st.rerun()

    sem_subjects_dict = active_course_data["semesters"][st.session_state.current_semester]
    available_subjects = list(sem_subjects_dict.keys())
    if st.session_state.current_subject not in available_subjects:
        st.session_state.current_subject = available_subjects[0]

    with deck_c3:
        chosen_subj = st.selectbox(
            "📚 3. Select Subject:",
            options=available_subjects,
            index=available_subjects.index(st.session_state.current_subject)
        )
        if chosen_subj != st.session_state.current_subject:
            st.session_state.current_subject = chosen_subj
            st.session_state.generated_gallery_sheets = []
            st.session_state.flashcards_data = []
            st.session_state.predictor_result = None
            st.session_state.dpp_questions = []
            st.session_state.pyq_questions = []
            save_user_memory()
            st.rerun()

    active_course = st.session_state.current_course
    active_sem = st.session_state.current_semester
    active_subj = st.session_state.current_subject
    subject_details = sem_subjects_dict[active_subj]

    # ================= BENTO OVERVIEW STRIP =================
    st.markdown(clean_html(f"""
    <div class="bento-grid">
        <div class="bento-tile">
            <div class="bento-label">Active Program</div>
            <div class="bento-val">{active_course_data['full_title']}</div>
        </div>
        <div class="bento-tile">
            <div class="bento-label">Selected Semester / Stage</div>
            <div class="bento-val" style="color:{active_theme['accent']};">{active_sem}</div>
        </div>
        <div class="bento-tile">
            <div class="bento-label">Current Subject</div>
            <div class="bento-val">{active_subj}</div>
        </div>
        <div class="bento-tile">
            <div class="bento-label">Developer & Contact</div>
            <div class="bento-val">Harsh Raj Soni</div>
        </div>
    </div>
    """), unsafe_allow_html=True)

    # ================= APP NAVIGATION BAR =================
    ref_tab_label = "⚖️ Bare Acts" if "Law" in active_course else "🔬 Formulas"
    nav_options = [
        "📝 Notes",
        "🔮 Exam Predictor",
        "🃏 3D Flashcards",
        "🔥 DPP (90-100 Qs)",
        "📚 PYQs Vault",
        "🎯 Mock Test",
        ref_tab_label,
        "🤖 AI Mentor",
        "📖 Syllabus",
        "⭐ Feedback"
    ]
    if "Python" in active_subj or "BCA" in active_course:
        nav_options.append("💻 Code Lab")

    selected_nav = st.radio(
        label="App Navigation",
        options=nav_options,
        horizontal=True,
        index=0,
        label_visibility="collapsed"
    )

    # ================= SECTION 1: NOTES REGISTER GALLERY =================
    if selected_nav == "📝 Notes":
        st.markdown(clean_html(f"""
        <div class="bento-card" style="margin-bottom:12px;">
            <div style="font-size:18px; font-weight:800; color:#FFFFFF;">📖 Smart Handwritten Notes — {active_sem} • {active_subj}</div>
            <div style="font-size:12.5px; color:#CBD5E1;">Tailored strictly to <b>{active_sem}</b> syllabus with balanced 3-column tables (+25 XP).</div>
        </div>
        """), unsafe_allow_html=True)

        c1, c2 = st.columns([2.6, 1])
        with c1:
            suggested = subject_details.get("topics", [])
            chosen_topic = st.selectbox(f"📌 Select {active_sem} Topic:", suggested)
            custom_topic = st.text_input("✨ Or Type Any Custom Topic:", placeholder="e.g. Enter any topic from this semester...")
        with c2:
            notes_lang = st.selectbox("🌐 Language:", ["Hinglish", "English", "Hindi"])

        final_topic = custom_topic.strip() if custom_topic.strip() else chosen_topic

        if st.button(f"✨ Generate {active_sem} Register Notes (+25 XP)", use_container_width=True):
            st.session_state.current_topic = final_topic
            st.session_state.active_sheet_index = 0
            add_student_xp(25)

            with st.spinner(f"Crafting {active_sem} register sheets for '{final_topic}'..."):
                sheets_out = generate_multi_sheets_html(
                    final_topic, active_subj, active_course_data["full_title"], active_sem, notes_lang
                )
                if sheets_out:
                    st.session_state.generated_gallery_sheets = sheets_out
                    st.session_state.active_sheet_index = 0
                    if not st.session_state.feedback_popup_shown:
                        st.session_state.trigger_feedback_modal = True
                    st.rerun()

        if st.session_state.generated_gallery_sheets:
            sheets = st.session_state.generated_gallery_sheets
            total_sheets = len(sheets)

            if st.session_state.active_sheet_index is not None:
                cur_i = min(st.session_state.active_sheet_index, total_sheets - 1)
                nav_c1, nav_c2, nav_c3 = st.columns([1.2, 2, 1.2])
                with nav_c1:
                    if st.button("⬅️ Previous Page", disabled=(cur_i == 0), use_container_width=True):
                        st.session_state.active_sheet_index = max(0, cur_i - 1)
                        st.rerun()
                with nav_c2:
                    if st.button(f"🗂️ View All {total_sheets} Pages Grid (Page {cur_i + 1}/{total_sheets})", use_container_width=True):
                        st.session_state.active_sheet_index = None
                        st.rerun()
                with nav_c3:
                    if st.button("Next Page ➡️", disabled=(cur_i == total_sheets - 1), use_container_width=True):
                        st.session_state.active_sheet_index = min(total_sheets - 1, cur_i + 1)
                        st.rerun()

                st.html(sheets[cur_i])
            else:
                grid_cols = st.columns(3)
                for idx, _ in enumerate(sheets):
                    with grid_cols[idx % 3]:
                        st.markdown(clean_html(f"""
                        <div class="bento-card" style="text-align:center; margin-bottom:8px;">
                            <div style="font-size:15px; font-weight:800; color:{active_theme['accent']};">📄 Register Page #{idx + 1}</div>
                            <div style="font-size:11.5px; color:#CBD5E1; margin-top:4px;">{active_sem} • {final_topic[:26]}...</div>
                        </div>
                        """), unsafe_allow_html=True)
                        if st.button(f"Open Page #{idx + 1}", key=f"sheet_btn_{idx}", use_container_width=True):
                            st.session_state.active_sheet_index = idx
                            st.rerun()

    # ================= SECTION 2: EXAM PREDICTOR & PASSING STRATEGY =================
    elif selected_nav == "🔮 Exam Predictor":
        st.markdown(clean_html(f"""
        <div class="bento-card" style="margin-bottom:12px;">
            <div style="font-size:18px; font-weight:800; color:#FFFFFF;">🔮 Exam Predictor & Passing Strategy — {active_sem} • {active_subj}</div>
            <div style="font-size:12.5px; color:#CBD5E1;">High-scoring 80/20 units, 7 unique expected questions, aur step-by-step passing roadmap (+35 XP).</div>
        </div>
        """), unsafe_allow_html=True)

        p_c1, p_c2 = st.columns([2, 1])
        with p_c1:
            goal_mode = st.selectbox(
                "🎯 Select Target Strategy:",
                [
                    "🚀 Sure-Shot Pass & 75%+ High-Scoring Blueprint (Easy Units First)",
                    "👑 University Topper / High-Ranker Complete Blueprint",
                    "⚡ Last-Minute 3-Day Emergency Revision Blueprint"
                ]
            )
        with p_c2:
            prep_days = st.selectbox("📅 Days Left for Exam:", [3, 7, 15, 30], index=1)

        if st.button(f"🔮 Predict {active_sem} Top Questions & Generate Strategy (+35 XP)", use_container_width=True):
            add_student_xp(35)
            with st.spinner(f"Analyzing past trends & predicting top 7 unique questions for {active_sem} {active_subj}..."):
                st.session_state.predictor_result = generate_exam_predictor_blueprint(
                    active_course_data["full_title"],
                    active_sem,
                    active_subj,
                    subject_details.get("units", ""),
                    goal_mode,
                    prep_days
                )
            st.rerun()

        if st.session_state.predictor_result:
            res = st.session_state.predictor_result

            st.markdown(clean_html(f"""
            <div class="bento-card" style="margin-top:10px; margin-bottom:10px; border-left:5px solid {active_theme['accent']};">
                <div style="font-size:15.5px; font-weight:800; color:{active_theme['accent']};">📊 1. High-Weightage Scoring Units (80/20 Rule)</div>
            </div>
            """), unsafe_allow_html=True)
            st.info(res.get("scoring_units", ""))

            st.markdown(clean_html(f"""
            <div class="bento-card" style="margin-top:12px; margin-bottom:10px; border-left:5px solid {active_theme['accent2']};">
                <div style="font-size:15.5px; font-weight:800; color:{active_theme['accent2']};">🔥 2. Top {len(res.get('questions', []))} Expected Exam Questions ({active_sem} • {active_subj})</div>
            </div>
            """), unsafe_allow_html=True)

            for idx, pq in enumerate(res.get("questions", [])):
                st.markdown(clean_html(f"""
                <div class="predictor-q-card">
                    <span class="pred-badge">Q.{idx + 1} • {pq['type']} • {pq['prob']}</span>
                    <div style="font-size:15px; font-weight:700; color:#F8FAFC; margin-bottom:6px;">{pq['question']}</div>
                    <div style="font-size:13px; color:#CBD5E1; background:rgba(255,255,255,0.05); padding:7px 12px; border-radius:8px;">
                        <b>💡 Model Answer Hint:</b> {pq['hint']}
                    </div>
                </div>
                """), unsafe_allow_html=True)

            r_col1, r_col2 = st.columns(2)
            with r_col1:
                st.markdown(clean_html(f"""
                <div class="bento-card" style="margin-top:8px; margin-bottom:8px;">
                    <div style="font-size:15px; font-weight:800; color:{active_theme['accent']};">🗓️ 3. {prep_days}-Day Study Roadmap</div>
                </div>
                """), unsafe_allow_html=True)
                st.success(res.get("day_plan", ""))
            with r_col2:
                st.markdown(clean_html(f"""
                <div class="bento-card" style="margin-top:8px; margin-bottom:8px;">
                    <div style="font-size:15px; font-weight:800; color:{active_theme['accent2']};">✍️ 4. Examiner Paper-Attempt Hacks</div>
                </div>
                """), unsafe_allow_html=True)
                st.warning(res.get("exam_hacks", ""))

    # ================= SECTION 3: 3D INTERACTIVE FLIP FLASHCARDS =================
    elif selected_nav == "🃏 3D Flashcards":
        st.markdown(clean_html(f"""
        <div class="bento-card" style="margin-bottom:12px;">
            <div style="font-size:18px; font-weight:800; color:#FFFFFF;">🃏 3D Active-Recall Flashcards & Desi Mnemonics — {active_sem} ({active_subj})</div>
            <div style="font-size:12.5px; color:#CBD5E1;">Hover ya tap karke 3D card flip karein aur exam short-tricks yaad karein!</div>
        </div>
        """), unsafe_allow_html=True)

        fc_c1, fc_c2 = st.columns([2, 1])
        with fc_c1:
            fc_topic = st.selectbox(f"Select {active_sem} Topic:", subject_details.get("topics", []))
        with fc_c2:
            st.write("")
            if st.button("⚡ Generate 3D Flashcards (+30 XP)", use_container_width=True):
                add_student_xp(30)
                with st.spinner(f"Building {active_sem} 3D Flashcards & Mnemonics..."):
                    st.session_state.flashcards_data = generate_3d_flashcards(
                        fc_topic, active_subj, active_course_data["full_title"], active_sem
                    )
                    mnem_prompt = f"Create 2 funny, memorable Desi Hinglish Mnemonics / Short Tricks for '{fc_topic}' ({active_sem} - {active_subj}) in 4 crisp bullet lines."
                    st.session_state.cheatsheet_html = execute_ai_query("You are an exam memory wizard.", mnem_prompt, max_budget=600)
                st.rerun()

        if st.session_state.flashcards_data:
            cards_html = '<div class="flip-card-grid">'
            for i, c in enumerate(st.session_state.flashcards_data):
                cards_html += (
                    f'<div class="flip-card">'
                    f'<div class="flip-card-inner">'
                    f'<div class="flip-card-front">'
                    f'<div style="font-size:11px; font-weight:700; color:{active_theme["accent"]}; text-transform:uppercase; letter-spacing:1px; margin-bottom:6px;">{active_sem} • Card #{i+1} ↻</div>'
                    f'<div style="font-size:15px; font-weight:700; line-height:1.4;">{c["front"]}</div>'
                    f'</div>'
                    f'<div class="flip-card-back">'
                    f'<div style="font-size:11px; font-weight:700; color:#FDE047; margin-bottom:6px;">✔ Answer & Key Trick</div>'
                    f'<div style="font-size:13.5px; line-height:1.45;">{c["back"]}</div>'
                    f'</div>'
                    f'</div>'
                    f'</div>'
                )
            cards_html += "</div>"
            st.markdown(clean_html(cards_html), unsafe_allow_html=True)

        if st.session_state.cheatsheet_html:
            st.markdown(clean_html(f"""
            <div class="bento-card" style="margin-top:10px; border-left:5px solid {active_theme['accent']};">
                <div style="font-size:15px; font-weight:800; color:{active_theme['accent']}; margin-bottom:6px;">🧠 Instant Desi Mnemonics & Memory Hacks</div>
            </div>
            """), unsafe_allow_html=True)
            st.info(st.session_state.cheatsheet_html)

    # ================= SECTION 4: DPP (90-100 QUESTIONS MARATHON) =================
    elif selected_nav == "🔥 DPP (90-100 Qs)":
        st.markdown(clean_html(f"""
        <div class="bento-card" style="margin-bottom:12px;">
            <div style="font-size:18px; font-weight:800; color:#FFFFFF;">🔥 Daily Practice Problems (DPP) — {active_sem} • {active_subj}</div>
            <div style="font-size:12.5px; color:#CBD5E1;">Generates unique questions strictly matched to <b>{active_sem}</b> syllabus.</div>
        </div>
        """), unsafe_allow_html=True)

        c1, c2, c3 = st.columns([2, 1, 1])
        with c1:
            dpp_topic_list = subject_details.get("topics", [])
            sel_dpp_topic = st.selectbox(f"Select {active_sem} Chapter:", dpp_topic_list)
            custom_dpp = st.text_input("Or Custom Chapter:", placeholder="e.g. Unit 1 & 2 Combined...")
        with c2:
            dpp_target_count = st.selectbox("Total Questions:", [90, 100, 45, 15], index=3)
        with c3:
            page_size = st.selectbox("Qs Per Screen:", [3, 5, 10], index=0)

        final_dpp_topic = custom_dpp.strip() if custom_dpp.strip() else sel_dpp_topic

        col_btn1, col_btn2 = st.columns([2, 1])
        with col_btn1:
            if st.button(f"🚀 Generate {dpp_target_count}-Question {active_sem} DPP (+40 XP)", use_container_width=True):
                st.session_state.current_topic = final_dpp_topic
                add_student_xp(40)
                qs = generate_90_100_dpp_marathon(
                    final_dpp_topic, active_course_data["full_title"], active_sem, active_subj, target_count=dpp_target_count
                )
                if qs:
                    st.session_state.dpp_questions = qs
                    st.session_state.dpp_user_answers = {}
                    st.session_state.dpp_submitted = False
                    st.session_state.dpp_page = 0
                    st.rerun()
        with col_btn2:
            if st.session_state.dpp_questions:
                if st.button("➕ Add 15 More Qs", use_container_width=True):
                    with st.spinner("Appending 15 more questions..."):
                        extra = generate_batch_questions(
                            final_dpp_topic, active_course_data["full_title"], active_sem, active_subj, count=15,
                            batch_num=(len(st.session_state.dpp_questions) // 15) + 1
                        )
                        existing_norms = {re.sub(r"[^a-z0-9]", "", x["question"].lower()) for x in st.session_state.dpp_questions}
                        for q in extra:
                            norm = re.sub(r"[^a-z0-9]", "", q["question"].lower())
                            if norm not in existing_norms:
                                existing_norms.add(norm)
                                q["q_no"] = len(st.session_state.dpp_questions) + 1
                                st.session_state.dpp_questions.append(q)
                        st.rerun()

        if st.session_state.dpp_questions:
            dpp_list = st.session_state.dpp_questions
            total_dpp = len(dpp_list)
            total_pages = max(1, (total_dpp + page_size - 1) // page_size)
            cur_page = min(st.session_state.dpp_page, total_pages - 1)

            start_idx = cur_page * page_size
            end_idx = min(start_idx + page_size, total_dpp)
            answered_count = len([v for v in st.session_state.dpp_user_answers.values() if v is not None])

            p_c1, p_c2, p_c3 = st.columns([1.2, 2.2, 1.2])
            with p_c1:
                if st.button("⬅️ Prev Page", disabled=(cur_page == 0), key="dpp_prev_top", use_container_width=True):
                    st.session_state.dpp_page = max(0, cur_page - 1)
                    st.rerun()
            with p_c2:
                st.markdown(f"<div style='text-align:center; padding-top:6px; font-size:13px;'><b>Page {cur_page + 1}/{total_pages}</b> (Qs {start_idx + 1}–{end_idx} of {total_dpp}) • Ticked: {answered_count}</div>", unsafe_allow_html=True)
            with p_c3:
                if st.button("Next Page ➡️", disabled=(cur_page >= total_pages - 1), key="dpp_next_top", use_container_width=True):
                    st.session_state.dpp_page = min(total_pages - 1, cur_page + 1)
                    st.rerun()

            for idx in range(start_idx, end_idx):
                q_data = dpp_list[idx]
                q_num = idx + 1
                st.markdown(clean_html(f"""
                <div class="question-card">
                    <div class="question-header">
                        <span class="q-number-tag">DPP Q.{q_num} • {q_data.get('year_tag', active_sem)}</span>
                        <span class="q-marks-tag">+4 / -1 OMR</span>
                    </div>
                    <div class="q-text">{q_data.get('question', '')}</div>
                </div>
                """), unsafe_allow_html=True)

                opts = q_data.get("options", [])
                prev_choice = st.session_state.dpp_user_answers.get(idx, None)
                opt_index = opts.index(prev_choice) if prev_choice in opts else None

                chosen = st.radio(
                    f"Tick Option for Q.{q_num}:",
                    options=opts,
                    index=opt_index,
                    key=f"dpp_radio_{idx}"
                )
                st.session_state.dpp_user_answers[idx] = chosen

                if st.session_state.dpp_submitted:
                    correct = q_data.get("correct_option", "")
                    if chosen == correct:
                        st.success(f"✔ **Correct!** ({correct}) — {q_data.get('explanation', '')}")
                    else:
                        st.error(f"✖ **Key:** {correct} | **Exp:** {q_data.get('explanation', '')}")

            if st.button("📝 Submit DPP & Calculate Score (+50 XP)", type="primary", use_container_width=True):
                st.session_state.dpp_submitted = True
                add_student_xp(50)
                if not st.session_state.feedback_popup_shown:
                    st.session_state.trigger_feedback_modal = True
                st.rerun()

            if st.session_state.dpp_submitted:
                correct_cnt = sum(1 for i, q in enumerate(dpp_list) if st.session_state.dpp_user_answers.get(i) == q.get("correct_option"))
                wrong_cnt = sum(1 for i, q in enumerate(dpp_list) if st.session_state.dpp_user_answers.get(i) and st.session_state.dpp_user_answers.get(i) != q.get("correct_option"))
                unattempted = total_dpp - (correct_cnt + wrong_cnt)
                total_marks = (correct_cnt * 4) - (wrong_cnt * 1)
                st.info(f"📊 **{active_sem} DPP Score:** {total_marks} / {total_dpp * 4}  |  ✔ Correct: {correct_cnt}  |  ✖ Wrong: {wrong_cnt}  |  ⚪ Left: {unattempted}")

    # ================= SECTION 5: IN-APP PYQS VAULT =================
    elif selected_nav == "📚 PYQs Vault":
        st.markdown(clean_html(f"""
        <div class="bento-card" style="margin-bottom:12px;">
            <div style="font-size:18px; font-weight:800; color:#FFFFFF;">📚 Official Past Papers ({active_sem}) — {active_subj}</div>
            <div style="font-size:12.5px; color:#CBD5E1;">Solve real past examination questions for <b>{active_sem}</b> directly inside the app.</div>
        </div>
        """), unsafe_allow_html=True)

        pyqs_list = subject_details.get("pyqs_years", [f"{active_sem} Official Paper"])
        c1, c2, c3, c4 = st.columns([2, 0.9, 0.9, 1.2])
        with c1:
            chosen_year = st.selectbox("Select Exam Paper:", pyqs_list)
        with c2:
            pyq_count = st.selectbox("Paper Qs:", [15, 30, 45], index=0)
        with c3:
            pyq_per_page = st.selectbox("Qs / Page:", [3, 5, 10], index=0)
        with c4:
            pyq_view_mode = st.selectbox("Mode:", ["📝 OMR Mode", "📄 Booklet Mode"])

        if st.button(f"📖 Open {chosen_year} Inside App (+30 XP)", use_container_width=True):
            add_student_xp(30)
            all_pyqs = []
            seen_p = set()
            batch_sz = 15
            batches = (pyq_count + batch_sz - 1) // batch_sz
            prog = st.progress(0, text=f"Loading {chosen_year}...")
            for b in range(1, batches + 1):
                need = min(batch_sz, pyq_count - len(all_pyqs))
                if need <= 0:
                    break
                chunk = generate_batch_questions(
                    f"Full {active_subj}", active_course_data["full_title"], active_sem, active_subj,
                    count=need, batch_num=b, is_pyq=True, pyq_year=chosen_year
                )
                if chunk:
                    for q in chunk:
                        norm = re.sub(r"[^a-z0-9]", "", q["question"].lower())
                        if norm not in seen_p:
                            seen_p.add(norm)
                            q["q_no"] = len(all_pyqs) + 1
                            all_pyqs.append(q)
                else:
                    break
                prog.progress(min(b / batches, 1.0))
            prog.empty()
            if all_pyqs:
                st.session_state.pyq_questions = all_pyqs
                st.session_state.pyq_user_answers = {}
                st.session_state.pyq_submitted = False
                st.session_state.pyq_page = 0
                st.rerun()

        if st.session_state.pyq_questions:
            q_list = st.session_state.pyq_questions
            total_q = len(q_list)
            tot_pyq_pages = max(1, (total_q + pyq_per_page - 1) // pyq_per_page)
            cur_p = min(st.session_state.pyq_page, tot_pyq_pages - 1)
            s_i = cur_p * pyq_per_page
            e_i = min(s_i + pyq_per_page, total_q)

            nav1, nav2, nav3 = st.columns([1.2, 2.2, 1.2])
            with nav1:
                if st.button("⬅️ Prev Page", disabled=(cur_p == 0), key="pyq_p_prev", use_container_width=True):
                    st.session_state.pyq_page = max(0, cur_p - 1)
                    st.rerun()
            with nav2:
                st.markdown(f"<div style='text-align:center; padding-top:6px; font-size:13px;'><b>{chosen_year} — Page {cur_p + 1}/{tot_pyq_pages}</b> (Q.{s_i + 1}–{e_i})</div>", unsafe_allow_html=True)
            with nav3:
                if st.button("Next Page ➡️", disabled=(cur_p >= tot_pyq_pages - 1), key="pyq_p_next", use_container_width=True):
                    st.session_state.pyq_page = min(tot_pyq_pages - 1, cur_p + 1)
                    st.rerun()

            if pyq_view_mode == "📄 Booklet Mode":
                booklet_parts = [f'<div class="inapp-paper-booklet"><h4 style="margin:0 0 10px 0; color:#0F172A;">{chosen_year} ({active_sem}) — Booklet Page {cur_p + 1}/{tot_pyq_pages}</h4>']
                for idx in range(s_i, e_i):
                    q_data = q_list[idx]
                    opts_html = "".join([f"<div style='margin:3px 0 3px 12px; font-size:13.5px; color:#1E293B;'>{o}</div>" for o in q_data.get("options", [])])
                    item_html = (
                        f'<div style="border-bottom:1px dashed #CBD5E1; padding:10px 0; color:#0F172A;">'
                        f'<div style="font-size:14.5px; font-weight:700; color:#0F172A; margin-bottom:4px;">Q.{idx + 1}: {q_data.get("question", "")}</div>'
                        f'{opts_html}'
                        f'<details style="margin-top:6px; background:#F1F5F9; padding:6px 12px; border-radius:8px; font-size:13px; color:#0F172A; cursor:pointer;">'
                        f'<summary style="font-weight:700; color:#0284C7;">✔ View Answer Key & Explanation</summary>'
                        f'<div style="margin-top:4px;"><b>Official Key:</b> {q_data.get("correct_option", "")}</div>'
                        f'<div><b>Explanation:</b> {q_data.get("explanation", "")}</div>'
                        f'</details>'
                        f'</div>'
                    )
                    booklet_parts.append(item_html)
                booklet_parts.append("</div>")
                st.markdown(clean_html("\n".join(booklet_parts)), unsafe_allow_html=True)
            else:
                for idx in range(s_i, e_i):
                    q_data = q_list[idx]
                    q_num = idx + 1
                    st.markdown(clean_html(f"""
                    <div class="question-card">
                        <div class="question-header">
                            <span class="q-number-tag">Q.{q_num} • {q_data.get('year_tag', chosen_year)}</span>
                            <span class="q-marks-tag">+4 / -1</span>
                        </div>
                        <div class="q-text">{q_data.get('question', '')}</div>
                    </div>
                    """), unsafe_allow_html=True)

                    opts = q_data.get("options", [])
                    prev_ans = st.session_state.pyq_user_answers.get(idx, None)
                    opt_i = opts.index(prev_ans) if prev_ans in opts else None

                    sel_ans = st.radio(f"Tick OMR #{q_num}:", options=opts, index=opt_i, key=f"pyq_radio_{idx}")
                    st.session_state.pyq_user_answers[idx] = sel_ans

                    if st.session_state.pyq_submitted:
                        correct = q_data.get("correct_option", "")
                        if sel_ans == correct:
                            st.success(f"✔ **Correct!** ({correct}) — {q_data.get('explanation', '')}")
                        else:
                            st.error(f"✖ **Official Key:** {correct} — {q_data.get('explanation', '')}")

                if st.button("📝 Submit PYQ Paper & Check Score", type="primary", use_container_width=True):
                    st.session_state.pyq_submitted = True
                    add_student_xp(40)
                    st.rerun()

                if st.session_state.pyq_submitted:
                    correct_cnt = sum(1 for i, q in enumerate(q_list) if st.session_state.pyq_user_answers.get(i) == q.get("correct_option"))
                    wrong_cnt = sum(1 for i, q in enumerate(q_list) if st.session_state.pyq_user_answers.get(i) and st.session_state.pyq_user_answers.get(i) != q.get("correct_option"))
                    st.info(f"📊 **{chosen_year} Score:** {(correct_cnt * 4) - wrong_cnt} / {total_q * 4}  |  ✔ Correct: {correct_cnt}  |  ✖ Wrong: {wrong_cnt}")

    # ================= SECTION 6: MOCK TEST =================
    elif selected_nav == "🎯 Mock Test":
        st.markdown(clean_html(f"""
        <div class="bento-card" style="margin-bottom:12px;">
            <div style="font-size:18px; font-weight:800; color:#FFFFFF;">🎯 Rapid Mock Test — {active_sem} • {active_subj}</div>
        </div>
        """), unsafe_allow_html=True)

        c1, c2, c3 = st.columns([2.2, 1, 1])
        with c1:
            exam_topic = st.text_input("Topic Scope:", value=st.session_state.current_topic if st.session_state.current_topic else active_subj)
        with c2:
            mock_q_cnt = st.selectbox("Questions:", [10, 15, 20], index=0)
        with c3:
            mock_per_page = st.selectbox("Qs / Page:", [3, 5, 10], index=0)

        if st.button(f"🚀 Start {active_sem} Mock Test (+25 XP)", use_container_width=True):
            add_student_xp(25)
            with st.spinner("Preparing Mock Paper..."):
                qs = generate_batch_questions(exam_topic, active_course_data["full_title"], active_sem, active_subj, count=mock_q_cnt)
                if qs:
                    st.session_state.active_exam_questions = qs
                    st.session_state.exam_user_answers = {}
                    st.session_state.exam_submitted = False
                    st.session_state.mock_page = 0
                    st.rerun()

        if st.session_state.active_exam_questions:
            q_list = st.session_state.active_exam_questions
            tot_m = len(q_list)
            m_pages = max(1, (tot_m + mock_per_page - 1) // mock_per_page)
            cur_mp = min(st.session_state.mock_page, m_pages - 1)
            ms_i = cur_mp * mock_per_page
            me_i = min(ms_i + mock_per_page, tot_m)

            mc1, mc2, mc3 = st.columns([1.2, 2.2, 1.2])
            with mc1:
                if st.button("⬅️ Prev", disabled=(cur_mp == 0), key="m_prev", use_container_width=True):
                    st.session_state.mock_page = max(0, cur_mp - 1)
                    st.rerun()
            with mc2:
                st.markdown(f"<div style='text-align:center; padding-top:6px; font-size:13px;'><b>Page {cur_mp + 1}/{m_pages}</b></div>", unsafe_allow_html=True)
            with mc3:
                if st.button("Next ➡️", disabled=(cur_mp >= m_pages - 1), key="m_next", use_container_width=True):
                    st.session_state.mock_page = min(m_pages - 1, cur_mp + 1)
                    st.rerun()

            for idx in range(ms_i, me_i):
                q_data = q_list[idx]
                q_num = idx + 1
                st.markdown(clean_html(f"""
                <div class="question-card">
                    <div class="question-header"><span class="q-number-tag">Question {q_num} • {active_sem}</span><span class="q-marks-tag">+4 / -1</span></div>
                    <div class="q-text">{q_data.get('question', '')}</div>
                </div>
                """), unsafe_allow_html=True)
                opts = q_data.get("options", [])
                prev_m = st.session_state.exam_user_answers.get(idx, None)
                m_idx = opts.index(prev_m) if prev_m in opts else None
                sel_m = st.radio(f"Answer Q.{q_num}:", options=opts, key=f"mock_q_{idx}", index=m_idx)
                st.session_state.exam_user_answers[idx] = sel_m

                if st.session_state.exam_submitted:
                    correct = q_data.get("correct_option", "")
                    if sel_m == correct:
                        st.success(f"✔ **Correct!** ({correct}) — {q_data.get('explanation', '')}")
                    else:
                        st.error(f"✖ **Key:** {correct} — {q_data.get('explanation', '')}")

            if st.button("📝 Submit Mock Test", type="primary", use_container_width=True):
                st.session_state.exam_submitted = True
                st.rerun()

    # ================= SECTION 7: BARE ACTS & FORMULA LAB =================
    elif selected_nav == ref_tab_label:
        if "Law" in active_course:
            st.markdown(clean_html("""
            <div class="bento-card" style="margin-bottom:12px;">
                <div style="font-size:18px; font-weight:800; color:#FFFFFF;">⚖️ BNS 2023 vs IPC Section Mapper & Bare Act Reader</div>
            </div>
            """), unsafe_allow_html=True)
            with st.expander("⚔️ BNS/BNSS/BSA (2023) vs Old IPC/CrPC/IEA — Quick Chart", expanded=True):
                st.markdown("""
                * **Common Intention:** `Sec 3(5) BNS` ⬅️ *Sec 34 IPC*
                * **Private Defence:** `Sec 34–44 BNS` ⬅️ *Sec 96–106 IPC*
                * **Murder Punishment:** `Sec 103 BNS` ⬅️ *Sec 302 IPC*
                * **Organised Crime & Terrorism:** `Sec 111 & 113 BNS` *(New)*
                * **Zero FIR & e-FIR:** `Sec 173 BNSS` ⬅️ *Sec 154 CrPC*
                * **Maintenance of Wife/Parents:** `Sec 144 BNSS` ⬅️ *Sec 125 CrPC*
                * **Anticipatory Bail:** `Sec 482 BNSS` ⬅️ *Sec 438 CrPC*
                * **Electronic Records Evidence:** `Sec 61 & 63 BSA` ⬅️ *Sec 65B IEA*
                """)
            bare_query = st.text_input("🔍 Search Any Section, Article or Legal Maxim (e.g. 'Article 21', 'Section 103 BNS'):")
            if st.button("Read Bare Act & Case Laws", use_container_width=True) and bare_query.strip():
                with st.spinner("Fetching statutory text..."):
                    st.info(execute_ai_query("You are an Indian Law Encyclopedia.", f"Explain concisely with landmark cases: {bare_query}", max_budget=1000))
        else:
            st.markdown(clean_html(f"""
            <div class="bento-card" style="margin-bottom:12px;">
                <div style="font-size:18px; font-weight:800; color:#FFFFFF;">🔬 High-Yield Formula Sheet — {active_sem} • {active_subj}</div>
            </div>
            """), unsafe_allow_html=True)
            f_query = st.text_input("🔍 Type Chapter Name for Instant All-Formula Sheet:", value=f"{active_subj} ({active_sem})")
            if st.button("⚡ Generate Chapter Formula Cheat-Sheet", use_container_width=True):
                with st.spinner("Generating formulas..."):
                    st.info(execute_ai_query("You are a senior entrance & university faculty.", f"Give a clean bulleted formula & shortcut sheet for {f_query}", max_budget=1200))

    # ================= SECTION 8: AI MENTOR =================
    elif selected_nav == "🤖 AI Mentor":
        st.markdown(clean_html(f"""
        <div class="bento-card" style="margin-bottom:12px;">
            <div style="font-size:18px; font-weight:800; color:#FFFFFF;">🤖 1-on-1 AI Personal Mentor — {active_sem} • {active_subj}</div>
        </div>
        """), unsafe_allow_html=True)
        q = st.text_input(f"💬 Ask Any Doubt for {active_sem} ({active_subj}):")
        q_img = st.file_uploader("📷 Upload Question Photo (Optional):", type=["png", "jpg", "jpeg"])
        pil_q = Image.open(q_img) if q_img else None

        if st.button("✨ Ask AI Mentor (+20 XP)", use_container_width=True):
            if q.strip() or pil_q:
                add_student_xp(20)
                with st.spinner("Mentor solving step-by-step..."):
                    ans = execute_ai_query(f"You are a friendly top faculty for {active_course_data['full_title']} ({active_sem} - {active_subj}). Explain clearly.", q, max_budget=1400, image_input=pil_q)
                    st.write(ans)

    # ================= SECTION 9: SEMESTER SYLLABUS =================
    elif selected_nav == "📖 Syllabus":
        st.markdown(clean_html(f"""
        <div class="bento-card" style="margin-bottom:12px;">
            <div style="font-size:18px; font-weight:800; color:#FFFFFF;">📖 Official Syllabus — {active_course_data['full_title']} ({active_sem})</div>
            <div style="font-size:13.5px; color:#E2E8F0; margin-top:8px;"><b>{active_subj}:</b> {subject_details.get('units', '')}</div>
        </div>
        """), unsafe_allow_html=True)
        for s_k, s_v in sem_subjects_dict.items():
            with st.expander(f"📌 {active_sem} • {s_k} — Units & Topics", expanded=(s_k == active_subj)):
                st.write(s_v.get("units", ""))

    # ================= SECTION 10: FEEDBACK =================
    elif selected_nav == "⭐ Feedback":
        col_fb1, col_fb2 = st.columns([1.4, 1])
        with col_fb1:
            render_feedback_form_contents(context_key="main_tab")
        with col_fb2:
            st.markdown(clean_html(f"""
            <div class="bento-card">
                <div style="font-size:15px; font-weight:800; color:{active_theme['accent']};">📬 Developer Info</div>
                <div style="font-size:13.5px; color:#F8FAFC; margin-top:6px;"><b>Creator:</b> Harsh Raj Soni</div>
                <div style="font-size:13px; color:#CBD5E1; margin-top:2px;"><b>Email:</b> <code>{ADMIN_EMAIL}</code></div>
            </div>
            """), unsafe_allow_html=True)

    # ================= SECTION 11: PYTHON CODE LAB =================
    elif selected_nav == "💻 Code Lab":
        st.markdown(clean_html(f"""
        <div class="bento-card" style="margin-bottom:12px;">
            <div style="font-size:18px; font-weight:800; color:#FFFFFF;">💻 Interactive Python Code Lab — {active_sem}</div>
        </div>
        """), unsafe_allow_html=True)
        tb1, tb2 = st.columns([1, 1])
        with tb1:
            if st.button("➕ Add Code Cell", use_container_width=True):
                st.session_state.notebook_cells.append({"id": len(st.session_state.notebook_cells) + 1, "code": "# Write Python code\n", "output": "", "error": ""})
                st.rerun()
        with tb2:
            if st.button("🧹 Clear Outputs", use_container_width=True):
                for cell in st.session_state.notebook_cells:
                    cell["output"], cell["error"] = "", ""
                st.rerun()

        for idx, cell in enumerate(st.session_state.notebook_cells):
            c_ed, c_act = st.columns([8.5, 1.5])
            with c_ed:
                cell["code"] = st.text_area(f"Cell {cell['id']}", value=cell["code"], height=105, label_visibility="collapsed")
            with c_act:
                run_btn = st.button("▶️ Run", key=f"run_{cell['id']}", use_container_width=True)
                assist_btn = st.button("✨ Fix", key=f"as_{cell['id']}", use_container_width=True)

            if run_btn:
                buf = io.StringIO()
                try:
                    with contextlib.redirect_stdout(buf):
                        exec(cell["code"], {})
                    cell["output"] = buf.getvalue() if buf.getvalue() else "[Executed successfully]"
                    cell["error"] = ""
                except Exception as ex:
                    cell["output"], cell["error"] = "", str(ex)
            if assist_btn:
                cell["output"] = execute_ai_query(f"Explain and optimize this Python code for a {active_sem} BCA student.", cell["code"], max_budget=900)
                cell["error"] = ""
            if cell["output"]:
                st.code(cell["output"])
            if cell["error"]:
                st.error(cell["error"])
