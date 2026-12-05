import streamlit as st
import streamlit.components.v1 as components
from groq import Groq
import google.generativeai as genai
import io
import re
import os
import json
import html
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

# ================= APP CONFIG =================
st.set_page_config(
    page_title="Harsh's Lex & Tech Suite",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

ADMIN_EMAIL = "harshrajsoni92@gmail.com"
STORAGE_FILE = "user_memory_store.db"

def safe_get_secret(key, default=None):
    try:
        return st.secrets.get(key, default)
    except Exception:
        return default

def clean_html(raw_html):
    return "\n".join(line.lstrip() for line in raw_html.splitlines() if line.strip())

def clean_speech_text(text):
    """Sanitizes markdown/symbols so browser TTS reads naturally like a human teacher."""
    t = re.sub(r"[*#`_~>|]", " ", str(text))
    t = re.sub(r"\s+", " ", t).strip()
    return t

# ================= MASTER COURSE & SEMESTER DATABASE =================
COURSE_DATABASE = {
    "🩺 NEET": {
        "full_title": "NEET UG Medical Entrance",
        "exam_search_key": "NEET UG NTA",
        "stage_label": "Syllabus Stage",
        "semesters": {
            "Class 11 Syllabus": {
                "🧬 Zoology (11th)": {
                    "units": "Animal Kingdom • Structural Organisation • Biomolecules • Breathing & Exchange • Body Fluids & Circulation • Excretion • Locomotion • Neural & Chemical Control",
                    "topics": [
                        "Neural Control: Nerve Impulse & Action Potential",
                        "Locomotion: Sliding Filament Theory of Muscle Contraction",
                        "Body Fluids: Cardiac Cycle, ECG & Double Circulation",
                        "Chemical Coordination: Pituitary & Endocrine Hormones",
                        "Animal Kingdom: Non-Chordates & Chordates Classification"
                    ]
                },
                "🌿 Botany (11th)": {
                    "units": "Biological Classification • Plant Kingdom • Morphology & Anatomy • Cell Cycle & Division • Photosynthesis • Respiration • Plant Growth Regulators",
                    "topics": [
                        "Photosynthesis: Light Reaction, Z-Scheme & C3 vs C4 Pathways",
                        "Respiration: Glycolysis, Krebs Cycle & ETS",
                        "Cell Division: Mitosis vs Meiosis & Crossing Over",
                        "Plant Growth Regulators: Auxin, Gibberellin, Cytokinin & ABA",
                        "Plant Kingdom: Bryophytes, Pteridophytes & Gymnosperms"
                    ]
                },
                "🧪 Chemistry (11th)": {
                    "units": "Atomic Structure • Chemical Bonding • Thermodynamics • Equilibrium • Redox Reactions • General Organic Chemistry (GOC) • Hydrocarbons",
                    "topics": [
                        "Chemical Bonding: VSEPR Theory, Hybridization & MOT",
                        "Thermodynamics: First Law, Enthalpy & Gibbs Free Energy",
                        "Ionic Equilibrium: Buffer Solutions, pH & Solubility Product",
                        "GOC: Inductive, Resonance, Hyperconjugation & Isomerism",
                        "Hydrocarbons: Alkanes, Alkenes & Markovnikov/Peroxide Effect"
                    ]
                },
                "⚛️ Physics (11th)": {
                    "units": "Kinematics • Laws of Motion • Work Energy Power • Rotational Motion • Gravitation • Properties of Matter • Thermodynamics • SHM & Waves",
                    "topics": [
                        "Kinematics: Projectile Motion & Relative Velocity",
                        "Laws of Motion: Friction, Pulley Systems & Banking of Roads",
                        "Rotational Motion: Moment of Inertia, Torque & Rolling",
                        "Gravitation: Escape Velocity, Orbital Velocity & Kepler Laws",
                        "Thermodynamics: Isothermal, Adiabatic Processes & Carnot Engine"
                    ]
                }
            },
            "Class 12 Syllabus": {
                "🧬 Zoology (12th)": {
                    "units": "Human Reproduction • Reproductive Health • Evolution • Human Health & Disease • Biotechnology Principles & Applications",
                    "topics": [
                        "Human Reproduction: Gametogenesis & Menstrual Cycle",
                        "Human Health: Immunity, Malaria Life Cycle, AIDS & Cancer",
                        "Biotechnology: PCR, Restriction Enzymes & Recombinant DNA",
                        "Evolution: Hardy-Weinberg Principle & Natural Selection"
                    ]
                },
                "🌿 Botany (12th)": {
                    "units": "Sexual Reproduction in Flowering Plants • Principles of Inheritance • Molecular Basis of Inheritance • Microbes • Ecology & Biodiversity",
                    "topics": [
                        "Molecular Basis: DNA Replication, Transcription & Lac Operon",
                        "Genetics: Mendelian Dihybrid Cross, Linkage & Pedigree",
                        "Angiosperms: Double Fertilization & Embryo Sac Development",
                        "Ecology: Population Interactions, Pyramids & Biodiversity"
                    ]
                },
                "🧪 Chemistry (12th)": {
                    "units": "Solutions • Electrochemistry • Chemical Kinetics • d & f Block • Coordination Compounds • Haloalkanes • Alcohols • Aldehydes • Amines • Biomolecules",
                    "topics": [
                        "Electrochemistry: Nernst Equation, Kohlrausch Law & Cells",
                        "Coordination Compounds: Werner Theory, IUPAC & CFT Splitting",
                        "Haloalkanes: SN1 vs SN2 Reaction Mechanisms & Stereochemistry",
                        "Aldehydes & Ketones: Aldol Condensation & Cannizzaro Reaction",
                        "Chemical Kinetics: First Order Rate Law & Arrhenius Equation"
                    ]
                },
                "⚛️ Physics (12th)": {
                    "units": "Electrostatics • Current Electricity • Magnetism & EMI • AC Circuits • Ray & Wave Optics • Dual Nature • Atoms & Nuclei • Semiconductors",
                    "topics": [
                        "Current Electricity: Kirchhoff Laws, Wheatstone & Meter Bridge",
                        "Ray Optics: Lens Maker Formula, Prism & Total Internal Reflection",
                        "Modern Physics: Photoelectric Effect, Bohr Model & de Broglie",
                        "Semiconductors: p-n Junction Diode, Zener & Logic Gates",
                        "Wave Optics: Young Double Slit Experiment (YDSE) & Interference"
                    ]
                }
            },
            "Full NEET Syllabus": {
                "🧬 Full Biology": {
                    "units": "Complete NCERT Class 11 + Class 12 Botany & Zoology High-Weightage Chapters",
                    "topics": [
                        "Genetics & Molecular Biology Complete NEET Revision",
                        "Human Physiology Integrated High-Yield Concepts",
                        "Plant Physiology: Photosynthesis, Respiration & PGR",
                        "Biotechnology, Ecology & Cell Biology NCERT Master Set"
                    ]
                },
                "🧪 Full Chemistry": {
                    "units": "Complete Physical, Organic & Inorganic NEET Chemistry",
                    "topics": [
                        "All Named Organic Reactions & Reagents Master Set",
                        "Chemical Bonding, Coordination & Periodic Trends",
                        "Physical Chemistry: Electro, Kinetics, Solutions & Thermo"
                    ]
                },
                "⚛️ Full Physics": {
                    "units": "Complete Mechanics, Electrodynamics, Optics & Modern Physics",
                    "topics": [
                        "Modern Physics, Semiconductors & Optics High-Scoring Set",
                        "Electrostatics, Current Electricity & Magnetism Revision",
                        "Mechanics, Rotational Motion & Gravitation Numericals"
                    ]
                }
            }
        }
    },
    "⚙️ JEE": {
        "full_title": "JEE Main & Advanced",
        "exam_search_key": "JEE Main Advanced NTA",
        "stage_label": "Syllabus Stage",
        "semesters": {
            "Class 11 Syllabus": {
                "📐 Mathematics (11th)": {
                    "units": "Quadratic Equations • Complex Numbers • Permutations & Combinations • Binomial Theorem • Sequence & Series • Straight Lines & Conic Sections",
                    "topics": [
                        "Conic Sections: Parabola, Ellipse & Hyperbola Tangents",
                        "Complex Numbers: De Moivre Theorem & Roots of Unity",
                        "Permutations, Combinations & Binomial Theorem",
                        "Sequence & Series: AP, GP, AGP & Telescoping Sum"
                    ]
                },
                "⚛️ Physics (11th)": {
                    "units": "Mechanics • Rotational Dynamics • Gravitation • Fluids • Thermodynamics • SHM & Mechanical Waves",
                    "topics": [
                        "Rotational Dynamics: Moment of Inertia, Torque & Pure Rolling",
                        "Work Energy Power & Conservation of Linear Momentum",
                        "SHM, String Waves & Doppler Effect",
                        "Thermodynamics & Kinetic Theory of Gases"
                    ]
                },
                "🧪 Chemistry (11th)": {
                    "units": "Atomic Structure • Chemical Bonding • GOC & Hydrocarbons • Chemical & Ionic Equilibrium • Thermodynamics",
                    "topics": [
                        "Chemical Bonding: MOT, Dipole Moment & Fajan Rule",
                        "Ionic Equilibrium: Buffer, Salt Hydrolysis & Ksp",
                        "GOC: Aromaticity, Acidity/Basicity Order & Isomerism"
                    ]
                }
            },
            "Class 12 Syllabus": {
                "📐 Mathematics (12th)": {
                    "units": "Functions & Limits • Continuity & Differentiability • Definite & Indefinite Integration • Differential Equations • Matrices & Determinants • Vectors & 3D • Probability",
                    "topics": [
                        "Definite Integration: King Property, Leibnitz Rule & Area",
                        "Matrices, Determinants & Cramer Rule Consistency",
                        "Vectors & 3D Geometry: Shortest Distance & Planes",
                        "Probability: Bayes Theorem & Binomial Distribution"
                    ]
                },
                "⚛️ Physics (12th)": {
                    "units": "Electrostatics & Capacitors • Current & Magnetism • EMI & AC • Ray & Wave Optics • Modern Physics",
                    "topics": [
                        "Electrostatics: Gauss Law, Potential & Dielectric Capacitors",
                        "EMI & AC: Faraday Law, LCR Circuits & Resonance",
                        "Wave Optics: YDSE, Thin Film Interference & Diffraction",
                        "Modern Physics: Photoelectric Effect & Nuclear Binding Energy"
                    ]
                },
                "🧪 Chemistry (12th)": {
                    "units": "Electrochemistry • Chemical Kinetics • Coordination Chemistry • Carbonyls, Carboxylic Acids & Amines",
                    "topics": [
                        "Electrochemistry: Nernst Equation & Faraday Electrolysis",
                        "Chemical Kinetics: First Order & Parallel Reactions",
                        "Organic Conversions: Aldol, Perkin, Hofmann & Grignard"
                    ]
                }
            },
            "Full JEE Syllabus": {
                "📐 Full Mathematics": {
                    "units": "Complete Calculus + Algebra + Coordinate Geometry + Vectors 3D",
                    "topics": ["Calculus Master Revision", "Matrices, Complex & Probability", "Conic Sections & 3D Geometry"]
                },
                "⚛️ Full Physics": {
                    "units": "Complete Mechanics + Electrodynamics + Optics + Modern Physics",
                    "topics": ["Rotational + Electrostatics Problems", "EMI, Optics & Modern Physics Rank Boosters"]
                },
                "🧪 Full Chemistry": {
                    "units": "Complete Physical, Organic & Inorganic JEE Syllabus",
                    "topics": ["Organic Multi-Step Conversions", "Coordination & Physical Chemistry Numericals"]
                }
            }
        }
    },
    "⚖️ Law": {
        "full_title": "Law & Judiciary (LL.B • CLAT • PCS-J • AIBE)",
        "exam_search_key": "CLAT PCS-J AIBE Indian Law",
        "stage_label": "Semester",
        "semesters": {
            "Semester 1": {
                "🏛️ Constitutional Law-I": {
                    "units": "Preamble • Citizenship (Art 5–11) • Fundamental Rights (Art 12–35) • Prerogative Writs (Art 32 & 226) • DPSP & Fundamental Duties (Art 36–51A)",
                    "topics": [
                        "Preamble & Basic Structure Doctrine (Kesavananda Bharati)",
                        "Golden Triangle: Articles 14, 19 & 21",
                        "Constitutional Remedies: Article 32 vs 226 & 5 Writs",
                        "State Definition (Art 12), Judicial Review (Art 13) & DPSP"
                    ]
                },
                "📜 Law of Contract-I": {
                    "units": "Indian Contract Act 1872 (Sec 1–75): Offer, Acceptance, Consideration, Capacity, Free Consent, Void Agreements, Frustration & Breach Damages",
                    "topics": [
                        "Offer, Acceptance, Revocation & Consideration (Sec 2–25 ICA)",
                        "Capacity & Minor Agreement (Mohori Bibee Case)",
                        "Free Consent: Coercion, Undue Influence, Fraud & Mistake",
                        "Doctrine of Frustration (Sec 56) & Breach Damages (Sec 73–75)"
                    ]
                },
                "⚖️ Law of Torts": {
                    "units": "Nature of Tort • General Defences • Vicarious Liability • Negligence • Strict & Absolute Liability • Consumer Protection Act 2019",
                    "topics": [
                        "Injuria Sine Damno vs Damnum Sine Injuria (Ashby v. White)",
                        "Strict Liability (Rylands v. Fletcher) vs Absolute Liability (M.C. Mehta)",
                        "Volenti Non Fit Injuria, Negligence & Res Ipsa Loquitur",
                        "Consumer Protection Act 2019: Rights & Commissions"
                    ]
                }
            },
            "Semester 2": {
                "🏛️ Constitutional Law-II": {
                    "units": "Union & State Executive • Parliament & State Legislature • Supreme Court & High Courts • Centre-State Relations • Emergency & Art 368 Amendment",
                    "topics": [
                        "President vs Governor: Ordinance & Pardoning Powers",
                        "Supreme Court Jurisdiction & Collegium System",
                        "Emergency Provisions (Art 352, 356, 360) & S.R. Bommai Case",
                        "Article 368 Amendment Procedure & 7th Schedule Doctrines"
                    ]
                },
                "📑 Special Contracts & TPA": {
                    "units": "Indemnity, Guarantee, Bailment, Pledge & Agency (Sec 124–238 ICA) • Transfer of Property Act 1882 • Specific Relief Act 1963",
                    "topics": [
                        "Indemnity vs Guarantee, Bailment, Pledge & Agency",
                        "TPA: Ostensible Owner (Sec 41), Election (Sec 35) & Lis Pendens (Sec 52)",
                        "Mortgages (Sec 58), Right of Redemption & Lease (Sec 105)"
                    ]
                },
                "👨‍👩‍👧 Family Law-I (Hindu)": {
                    "units": "Hindu Marriage Act 1955 • Hindu Succession Act 1956 (2005 Amendment) • Adoption & Maintenance Act 1956",
                    "topics": [
                        "Hindu Marriage Act: Conditions (Sec 5), Void Marriages & Divorce (Sec 13)",
                        "Hindu Succession Act: Daughters Coparcenary Rights (Vineeta Sharma)",
                        "Valid Adoption & Maintenance under HAMA 1956"
                    ]
                }
            },
            "Semester 3": {
                "⚔️ Criminal Law (BNS & IPC)": {
                    "units": "Bharatiya Nyaya Sanhita (BNS), 2023 [Sec 1–358] & IPC 1860: Mens Rea, General Exceptions, Offences Against Body & Property",
                    "topics": [
                        "Actus Reus, Mens Rea & Common Intention (Sec 3(5) BNS / 34 IPC)",
                        "General Exceptions (Sec 14–44 BNS) & Right of Private Defence",
                        "Culpable Homicide vs Murder (Sec 100–103 BNS / 299–302 IPC)",
                        "Theft, Snatching (Sec 304 BNS), Robbery, Dacoity & Organised Crime"
                    ]
                },
                "🕌 Family Law-II (Muslim)": {
                    "units": "Sources of Muslim Law • Nikah, Mahr & Talaq • Dissolution of Muslim Marriages Act 1939 • Maintenance, Hiba, Will & Waqf",
                    "topics": [
                        "Essentials of Nikah, Prompt vs Deferred Mahr",
                        "Triple Talaq (Shayara Bano Case) & Maintenance (Sec 144 BNSS)",
                        "Hiba (Gift), Wasiyat (Will 1/3rd Rule) & Waqf"
                    ]
                },
                "🧠 Jurisprudence": {
                    "units": "Analytical, Historical, Sociological & Natural Law Schools • Hohfeld Legal Rights • Possession & Ownership",
                    "topics": [
                        "Austin Command Theory, Kelsen Grundnorm & Hart",
                        "Savigny Volksgeist & Roscoe Pound Social Engineering",
                        "Possession vs Ownership & Corporate Legal Personality"
                    ]
                }
            },
            "Semester 4": {
                "🚔 Criminal Procedure (BNSS/CrPC)": {
                    "units": "Bharatiya Nagarik Suraksha Sanhita (BNSS), 2023 & CrPC 1973: Zero FIR, e-FIR, Arrest, Remand, Bail & Trials",
                    "topics": [
                        "Zero FIR, e-FIR (Sec 173 BNSS / 154 CrPC) & Cognizance",
                        "Arrest Rights & Police Custody Remand (Sec 187 BNSS)",
                        "Regular, Anticipatory (Sec 482 BNSS / 438 CrPC) & Default Bail"
                    ]
                },
                "🔍 Evidence Law (BSA/IEA)": {
                    "units": "Bharatiya Sakshya Adhiniyam (BSA), 2023 & IEA 1872: Res Gestae, Confessions, Dying Declaration, Electronic Evidence & Estoppel",
                    "topics": [
                        "Res Gestae (Sec 4 BSA) & Admissions vs Confessions",
                        "Dying Declaration (Sec 26 BSA / Sec 32 IEA)",
                        "Electronic & Digital Records Admissibility (Sec 61–63 BSA / 65B IEA)"
                    ]
                }
            },
            "Semester 5 & 6": {
                "🏛️ Civil Procedure (CPC)": {
                    "units": "Code of Civil Procedure 1908 (Sec 1–158 & Orders I–LI) • Limitation Act 1963",
                    "topics": [
                        "Res Sub Judice (Sec 10) & Res Judicata (Sec 11 CPC)",
                        "Rejection of Plaint (Order VII Rule 11) & Temporary Injunctions (Order XXXIX)",
                        "Appeals, Review, Revision & Limitation Act Sec 3–5"
                    ]
                },
                "🏢 Company Law, NI Act & ADR": {
                    "units": "Companies Act 2013 • Negotiable Instruments Act 1881 (Sec 138) • Arbitration & Conciliation Act 1996",
                    "topics": [
                        "Lifting of Corporate Veil & Indoor Management Rule",
                        "Cheque Dishonour Liability (Sec 138–143A NI Act)",
                        "Arbitration Act 1996: Sec 7, Sec 9 & Setting Aside Award (Sec 34)"
                    ]
                }
            }
        }
    },
    "💻 BCA": {
        "full_title": "Bachelor of Computer Applications (BCA)",
        "exam_search_key": "BCA University Exam",
        "stage_label": "Semester",
        "semesters": {
            "Semester 1": {
                "🐍 Python Programming": {
                    "units": "Unit 1: Python Architecture & Bytecode • Unit 2: Control Flow & Loops • Unit 3: Functions & Scope • Unit 4: Lists, Tuples, Dicts & Sets • Unit 5: File Handling & Exceptions",
                    "topics": [
                        "Python Architecture, Bytecode (.pyc) & PVM Memory Management",
                        "Control Flow, Loops, For-Else Construct & Prime/Fibonacci Logic",
                        "Functions, LEGB Scope Rule, Recursion & Lambda Expressions",
                        "Data Structures: Lists, Tuples, Dictionaries & Sets",
                        "File Handling (Read/Write) & Exception Handling (Try-Except)"
                    ]
                },
                "🖥️ Computer System Architecture (CSA)": {
                    "units": "Unit 1: Number Systems & Logic Gates • Unit 2: Boolean Algebra & K-Maps • Unit 3: Adders, MUX & Flip-Flops • Unit 4: CPU & Instruction Cycle • Unit 5: Cache Memory",
                    "topics": [
                        "Logic Gates, De-Morgan Theorem & Universal Gates (NAND/NOR)",
                        "Half Adder & Full Adder Circuit Design with Truth Table",
                        "K-Map 4-Variable Minimization & Grouping Rules",
                        "Flip-Flops (SR, JK, D, T) & Master-Slave Race Around",
                        "Instruction Cycle & Cache Memory Mapping Techniques"
                    ]
                },
                "📐 Mathematics-I": {
                    "units": "Unit 1: Matrices, Rank & Determinants • Unit 2: Set Theory, Relations & POSET • Unit 3: Differential Calculus & Limits • Unit 4: Statistics & Probability",
                    "topics": [
                        "Matrix Multiplication, Rank, Echelon Form & Cayley-Hamilton",
                        "Set Theory, Equivalence Relations & POSET Hasse Diagrams",
                        "L'Hopital Rule for Limits & Leibnitz n-th Derivative",
                        "Mean, Median, Mode, Standard Deviation & Probability"
                    ]
                }
            },
            "Semester 2": {
                "🌲 Data Structures": {
                    "units": "Arrays & Big-O • Linked Lists • Stacks & Queues • Trees & BST • Graphs & Sorting",
                    "topics": [
                        "Time & Space Complexity (Big-O, Omega, Theta)",
                        "Singly, Doubly & Circular Linked Lists",
                        "Stack (Infix to Postfix) & Circular Queue",
                        "BST Traversals, Quick Sort, Merge Sort & BFS/DFS"
                    ]
                },
                "⚙️ Operating Systems": {
                    "units": "OS Architecture • Process & CPU Scheduling • Deadlocks • Memory Management & Paging",
                    "topics": [
                        "CPU Scheduling (FCFS, SJF, Round Robin, Priority)",
                        "Deadlocks & Banker Avoidance Algorithm",
                        "Paging, Segmentation & Page Replacement (FIFO, LRU)"
                    ]
                }
            },
            "Semester 3": {
                "🗄️ DBMS": {
                    "units": "ER Model • SQL Queries & Joins • Normalization (1NF–BCNF) • ACID Transactions",
                    "topics": [
                        "ER Diagrams, Keys & Relational Algebra",
                        "SQL Joins, Views, Triggers & Subqueries",
                        "Normalization (1NF, 2NF, 3NF, BCNF) & ACID Properties"
                    ]
                },
                "☕ OOPs (Java / C++)": {
                    "units": "Classes & Objects • Inheritance & Polymorphism • Interfaces • Multithreading",
                    "topics": [
                        "Encapsulation, Abstraction, Inheritance & Polymorphism",
                        "Method Overloading vs Overriding & Interfaces",
                        "Exception Handling & Multithreading Lifecycle"
                    ]
                },
                "🌐 Computer Networks": {
                    "units": "OSI & TCP/IP • IPv4 Subnetting • TCP vs UDP • DNS & HTTP/HTTPS",
                    "topics": [
                        "OSI 7 Layers vs TCP/IP 4 Layers",
                        "IPv4 Subnetting, CIDR & Routing Protocols",
                        "TCP 3-Way Handshake, UDP & Network Security"
                    ]
                }
            },
            "Semester 4": {
                "🕸️ Web Technologies": {
                    "units": "HTML5 & CSS3 • JavaScript DOM & ES6 • Backend & REST APIs",
                    "topics": [
                        "HTML5 Semantic Elements, CSS Flexbox & Grid",
                        "JavaScript DOM, Async/Await & Fetch API",
                        "REST APIs, HTTP Methods & Cookies vs Sessions"
                    ]
                },
                "🛠️ Software Engineering": {
                    "units": "SDLC & Agile • SRS & DFD • Software Testing • COCOMO",
                    "topics": [
                        "Waterfall, Spiral & Agile Scrum Models",
                        "SRS, DFD & Black-Box vs White-Box Testing"
                    ]
                }
            },
            "Semester 5 & 6": {
                "🤖 AI & Machine Learning": {
                    "units": "Search Algorithms • Supervised & Unsupervised Learning • Neural Networks",
                    "topics": [
                        "BFS, DFS, A* Heuristic Search & Minimax",
                        "Linear/Logistic Regression, Decision Trees & K-Means",
                        "Neural Networks & Backpropagation"
                    ]
                },
                "☁️ Cloud & Cyber Security": {
                    "units": "IaaS/PaaS/SaaS • Cryptography • OWASP Top 10",
                    "topics": [
                        "Cloud Models (IaaS, PaaS, SaaS) & Virtualization",
                        "AES/RSA Cryptography & OWASP (SQLi, XSS)"
                    ]
                }
            }
        }
    },
    "🏛️ UPSC": {
        "full_title": "UPSC Civil Services (CSE)",
        "exam_search_key": "UPSC CSE Prelims Official",
        "stage_label": "Exam Stage",
        "semesters": {
            "Prelims GS Paper-I": {
                "📜 Indian Polity": {
                    "units": "Constitution • Fundamental Rights • Parliament • Judiciary • Federalism & Panchayati Raj",
                    "topics": [
                        "Fundamental Rights (Art 14–32) & Basic Structure",
                        "Parliamentary Committees, Money Bill & Anti-Defection",
                        "President, Governor & Panchayati Raj (73rd/74th Amendments)"
                    ]
                },
                "🌍 Economy & Geography": {
                    "units": "RBI Monetary Policy • Budget & Fiscal Policy • Indian Monsoon • Environment & Biodiversity",
                    "topics": [
                        "RBI Monetary Policy: Repo, CRR, SLR & Inflation",
                        "Indian Monsoon: El Nino, La Nina & IOD",
                        "National Parks, Biosphere Reserves & Climate Treaties"
                    ]
                }
            },
            "Prelims CSAT Paper-II": {
                "🧠 Quant & Reasoning": {
                    "units": "Number System • Percentage & Ratio • Syllogisms • Reading Comprehension",
                    "topics": [
                        "Number System, Divisibility & Remainder Theorem",
                        "Syllogisms, Seating Arrangement & Data Sufficiency",
                        "Reading Comprehension Inference & Assumptions"
                    ]
                }
            }
        }
    }
}

DIFFICULTY_CONFIG = {
    "🟢 Easy (Foundation)": {
        "xp": 40,
        "badge_color": "#22C55E",
        "prompt_rule": "EASY LEVEL: Ask direct conceptual, NCERT/standard textbook definitions, single-step formulas, or direct Bare Act section identification questions."
    },
    "🟡 Medium (Standard Exam)": {
        "xp": 75,
        "badge_color": "#EAB308",
        "prompt_rule": "MEDIUM LEVEL: Ask real standard examination difficulty questions requiring conceptual application, moderate 2-step numericals, or standard case-law rules."
    },
    "🟠 Hard (Analytical)": {
        "xp": 120,
        "badge_color": "#F97316",
        "prompt_rule": "HARD LEVEL: Ask tough analytical questions including Statement I & II, Assertion-Reason, multi-concept numericals, tricky exceptions, and fact-situation reasoning."
    },
    "🔴 Extreme (Ranker)": {
        "xp": 180,
        "badge_color": "#EF4444",
        "prompt_rule": "EXTREME RANKER LEVEL: Ask top-1% rank-decider questions with complex multi-concept integration, deep edge-cases, tricky distractors, and high-order problem solving."
    }
}

PYQ_YEARS = [str(y) for y in range(2026, 2014, -1)] + ["2015–2026 Mixed Marathon"]

# ================= PERSISTENT STORAGE & STATE INIT =================
def load_user_memory():
    default_data = {
        "last_course": "🩺 NEET",
        "last_semester": "Class 11 Syllabus",
        "last_subject": "🧬 Zoology (11th)",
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
                "ai_memory": st.session_state.ai_memory,
                "feedback_list": st.session_state.feedback_list,
                "xp_points": st.session_state.xp_points,
                "streak_days": st.session_state.streak_days
            }
    except Exception:
        pass

saved_state = load_user_memory()

init_course = saved_state.get("last_course", "🩺 NEET")
if init_course not in COURSE_DATABASE:
    init_course = "🩺 NEET"
init_sem = saved_state.get("last_semester", list(COURSE_DATABASE[init_course]["semesters"].keys())[0])
if init_sem not in COURSE_DATABASE[init_course]["semesters"]:
    init_sem = list(COURSE_DATABASE[init_course]["semesters"].keys())[0]
init_subj = saved_state.get("last_subject", list(COURSE_DATABASE[init_course]["semesters"][init_sem].keys())[0])
if init_subj not in COURSE_DATABASE[init_course]["semesters"][init_sem]:
    init_subj = list(COURSE_DATABASE[init_course]["semesters"][init_sem].keys())[0]

state_defaults = {
    "current_course": init_course,
    "current_semester": init_sem,
    "current_subject": init_subj,
    "ai_memory": saved_state.get("ai_memory", {}),
    "feedback_list": saved_state.get("feedback_list", []),
    "xp_points": saved_state.get("xp_points", 150),
    "streak_days": saved_state.get("streak_days", 4),
    "feedback_popup_shown": False,
    "trigger_feedback_modal": False,
    # Dedicated CBT Mock Portal States
    "cbt_portal_mode": "lobby",       # "lobby" | "exam" | "result"
    "cbt_questions": [],
    "cbt_answers": {},
    "cbt_marked": set(),
    "cbt_current_q": 0,
    "cbt_start_ts": 0.0,
    "cbt_duration_mins": 100,
    "cbt_level_used": "🟡 Medium (Standard Exam)",
    "cbt_topic_used": "",
    "cbt_ai_result_speech": "",
    "cbt_tutor_chat": [],
    "cbt_active_speech": "",
    "cbt_auto_speak_id": 0,
    "cbt_review_filter": "All",
    "cbt_review_page": 0,
    "last_audio_hash": "",
    # Other Module States
    "generated_gallery_sheets": [],
    "active_sheet_index": 0,
    "flashcards_data": [],
    "cheatsheet_text": "",
    "predictor_result": None,
    "dpp_questions": [],
    "dpp_user_answers": {},
    "dpp_submitted": False,
    "dpp_page": 0,
    "pyq_questions": [],
    "pyq_user_answers": {},
    "pyq_submitted": False,
    "pyq_page": 0,
    "pyq_web_status": "",
    "notebook_cells": [
        {
            "id": 1,
            "code": "# Python Lab\nname = 'Harsh Raj Soni'\nprint(f'Lex & Tech Suite Active | {name}')",
            "output": "",
            "error": ""
        }
    ]
}

for k, v in state_defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

def reset_workspace_on_switch():
    st.session_state.cbt_portal_mode = "lobby"
    st.session_state.cbt_questions = []
    st.session_state.cbt_answers = {}
    st.session_state.cbt_marked = set()
    st.session_state.cbt_current_q = 0
    st.session_state.cbt_ai_result_speech = ""
    st.session_state.cbt_tutor_chat = []
    st.session_state.cbt_active_speech = ""
    st.session_state.generated_gallery_sheets = []
    st.session_state.active_sheet_index = 0
    st.session_state.flashcards_data = []
    st.session_state.cheatsheet_text = ""
    st.session_state.predictor_result = None
    st.session_state.dpp_questions = []
    st.session_state.dpp_user_answers = {}
    st.session_state.dpp_submitted = False
    st.session_state.dpp_page = 0
    st.session_state.pyq_questions = []
    st.session_state.pyq_user_answers = {}
    st.session_state.pyq_submitted = False
    st.session_state.pyq_page = 0
    st.session_state.pyq_web_status = ""

def add_student_xp(amount=25):
    st.session_state.xp_points = st.session_state.get("xp_points", 150) + amount
    save_user_memory()

def get_student_rank(xp):
    if xp < 300:
        return "🌱 Aspirant"
    elif xp < 700:
        return "⚡ Scholar"
    elif xp < 1400:
        return "🔥 Conqueror"
    return "👑 Grandmaster"

# ================= DUAL ANTI-SLEEP HEARTBEAT =================
app_public_url = safe_get_secret("APP_URL", "")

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
    threading.Thread(target=run_server_keep_alive, args=(app_public_url,), daemon=True).start()

components.html(
    """
    <script>
    (function() {
        if (!window.__suiteKeepAliveInstalled) {
            window.__suiteKeepAliveInstalled = true;
            setInterval(function() {
                try { fetch(window.location.href, { method: 'GET', cache: 'no-store' }).catch(function(){}); } catch (e) {}
            }, 150000);
        }
    })();
    </script>
    """,
    height=0,
    width=0
)

# ================= DYNAMIC PALETTE & PORTAL CSS =================
THEME_PALETTES = {
    "🩺 NEET": {"accent": "#10B981", "accent2": "#06B6D4", "glow": "rgba(16, 185, 129, 0.22)"},
    "⚙️ JEE":  {"accent": "#F59E0B", "accent2": "#EF4444", "glow": "rgba(245, 158, 11, 0.22)"},
    "⚖️ Law":  {"accent": "#F43F5E", "accent2": "#A855F7", "glow": "rgba(244, 63, 94, 0.22)"},
    "💻 BCA":  {"accent": "#FACC15", "accent2": "#38BDF8", "glow": "rgba(250, 204, 21, 0.22)"},
    "🏛️ UPSC": {"accent": "#A855F7", "accent2": "#3B82F6", "glow": "rgba(168, 85, 247, 0.22)"}
}
active_theme = THEME_PALETTES.get(st.session_state.current_course, THEME_PALETTES["🩺 NEET"])
is_exam_portal = st.session_state.cbt_portal_mode in ("exam", "result")

STUDIO_CSS = f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&family=Kalam:wght@400;700&family=Patrick+Hand&display=swap');

    @keyframes portalMorph {{
        0% {{ opacity: 0; transform: scale(0.97) translateY(12px); filter: blur(4px); }}
        100% {{ opacity: 1; transform: scale(1) translateY(0); filter: blur(0px); }}
    }}
    @keyframes fadeSlide {{
        0% {{ opacity: 0; transform: translateY(8px); }}
        100% {{ opacity: 1; transform: translateY(0); }}
    }}
    @keyframes pulseDot {{
        0%, 100% {{ opacity: 1; transform: scale(1); }}
        50% {{ opacity: 0.35; transform: scale(1.3); }}
    }}

    html, body, [class*="css"] {{
        font-family: 'Inter', -apple-system, sans-serif;
    }}
    code, pre {{
        font-family: 'JetBrains Mono', monospace !important;
    }}

    .stApp {{
        background-color: {'#05070C' if is_exam_portal else '#090B10'} !important;
        background-image: radial-gradient(circle at 50% -10%, {active_theme['glow']} 0%, {'#05070C' if is_exam_portal else '#090B10'} 55%) !important;
        color: #F3F4F6;
        transition: background 0.5s ease;
    }}

    header[data-testid="stHeader"], footer, #MainMenu,
    .viewerBadge_container__1QSob, [data-testid="stStatusWidget"],
    .stDeployButton, div[data-testid="stToolbar"], div[data-testid="stDecoration"] {{
        display: none !important;
        visibility: hidden !important;
    }}

    .block-container {{
        padding-top: 0.65rem !important;
        padding-bottom: 2.5rem !important;
        max-width: {'1220px' if is_exam_portal else '1100px'} !important;
        animation: {'portalMorph 0.55s cubic-bezier(0.16, 1, 0.3, 1)' if is_exam_portal else 'fadeSlide 0.35s ease-out'};
    }}

    /* Top Studio Bar */
    .studio-header {{
        background: #11151F;
        border: 1px solid #22293B;
        border-radius: 14px;
        padding: 10px 18px;
        margin-bottom: 12px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 10px;
    }}
    .studio-brand {{
        display: flex;
        align-items: center;
        gap: 10px;
        font-size: 16px;
        font-weight: 800;
        color: #FFFFFF;
    }}
    .pulse-indicator {{
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #22C55E;
        box-shadow: 0 0 8px #22C55E;
        animation: pulseDot 2s infinite;
        display: inline-block;
    }}
    .studio-pills {{
        display: flex;
        align-items: center;
        gap: 8px;
        flex-wrap: wrap;
    }}
    .pill-tag {{
        background: #181E2C;
        border: 1px solid #2B354B;
        color: #E5E7EB;
        padding: 4px 11px;
        border-radius: 999px;
        font-size: 11.5px;
        font-weight: 600;
    }}
    .pill-accent {{
        background: {active_theme['glow']};
        border: 1px solid {active_theme['accent']};
        color: {active_theme['accent']};
        padding: 4px 11px;
        border-radius: 999px;
        font-size: 11.5px;
        font-weight: 700;
    }}

    /* CBT Exam Hall Banner */
    .cbt-hall-bar {{
        background: linear-gradient(90deg, #0D1322 0%, #141C30 100%);
        border: 1.5px solid {active_theme['accent']};
        border-radius: 16px;
        padding: 12px 20px;
        margin-bottom: 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 12px;
        box-shadow: 0 10px 30px rgba(0, 0, 0, 0.5), 0 0 22px {active_theme['glow']};
    }}

    /* Navigation Bar */
    div[data-testid="stRadio"] > div[role="radiogroup"] {{
        background: #11151F;
        border: 1px solid #22293B;
        padding: 6px 10px;
        border-radius: 12px;
        gap: 6px;
    }}

    /* Crisp Buttons */
    .stButton > button {{
        background: linear-gradient(135deg, {active_theme['accent']} 0%, {active_theme['accent2']} 100%) !important;
        color: #090B10 !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 0.45rem 0.9rem !important;
        font-weight: 700 !important;
        font-size: 12.5px !important;
        transition: transform 0.18s ease, filter 0.18s ease !important;
    }}
    .stButton > button:hover {{
        transform: translateY(-1px) !important;
        filter: brightness(1.08) !important;
    }}
    button[kind="secondary"] {{
        background: #181F30 !important;
        color: #E5E7EB !important;
        border: 1px solid #2E3A54 !important;
    }}

    /* Question Cards */
    .q-card {{
        background: #121722;
        border: 1px solid #232B3E;
        border-left: 4px solid {active_theme['accent']};
        border-radius: 14px;
        padding: 16px 20px;
        margin-bottom: 10px;
        animation: fadeSlide 0.25s ease-out;
    }}
    .q-meta {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        flex-wrap: wrap;
        gap: 6px;
        margin-bottom: 8px;
        font-size: 11.5px;
        color: #9CA3AF;
    }}
    .q-badge {{
        background: #1C2333;
        border: 1px solid {active_theme['accent']};
        color: {active_theme['accent']};
        padding: 2px 10px;
        border-radius: 8px;
        font-weight: 700;
    }}
    .q-body {{
        font-size: 16px;
        font-weight: 600;
        color: #F9FAFB;
        line-height: 1.6;
    }}

    /* Result KPI Strip */
    .result-kpi-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
        gap: 10px;
        margin: 12px 0;
    }}
    .kpi-card {{
        background: #121826;
        border: 1px solid #243047;
        border-radius: 14px;
        padding: 14px;
        text-align: center;
    }}
    .kpi-num {{
        font-size: 24px;
        font-weight: 800;
        color: #FFFFFF;
    }}
    .kpi-lbl {{
        font-size: 11px;
        text-transform: uppercase;
        letter-spacing: 0.7px;
        color: #9CA3AF;
        margin-top: 2px;
    }}

    /* Chat Bubbles for AI Teacher */
    .tutor-msg {{
        background: #131B2E;
        border-left: 4px solid {active_theme['accent']};
        border-radius: 12px;
        padding: 12px 16px;
        margin-bottom: 8px;
        font-size: 14px;
        line-height: 1.55;
        color: #F3F4F6;
    }}
    .student-msg {{
        background: #1C2436;
        border-right: 4px solid #60A5FA;
        border-radius: 12px;
        padding: 10px 14px;
        margin-bottom: 8px;
        font-size: 13.5px;
        color: #E5E7EB;
        text-align: right;
    }}

    .panel-box {{
        background: #121722;
        border: 1px solid #232B3E;
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 12px;
    }}

    /* 3D Flashcards */
    .flip-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
        gap: 14px;
        margin: 12px 0;
    }}
    .flip-card {{
        height: 185px;
        perspective: 1000px;
        cursor: pointer;
    }}
    .flip-inner {{
        position: relative;
        width: 100%;
        height: 100%;
        text-align: center;
        transition: transform 0.55s cubic-bezier(0.16, 1, 0.3, 1);
        transform-style: preserve-3d;
    }}
    .flip-card:hover .flip-inner {{
        transform: rotateY(180deg);
    }}
    .flip-front, .flip-back {{
        position: absolute;
        width: 100%;
        height: 100%;
        backface-visibility: hidden;
        -webkit-backface-visibility: hidden;
        border-radius: 14px;
        padding: 16px;
        box-sizing: border-box;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
    }}
    .flip-front {{ background: #141A27; border: 1px solid #2A344B; color: #F9FAFB; }}
    .flip-back {{ background: #1B2436; border: 1.5px solid {active_theme['accent']}; color: #FFFFFF; transform: rotateY(180deg); }}

    /* Notebook Sheet */
    .register-wrap {{ display: flex; justify-content: center; margin: 10px 0; }}
    .notebook-sheet {{
        background-color: #fbfbf8 !important;
        background-image:
            linear-gradient(90deg, transparent 36px, #ef4444 36px, #ef4444 37.5px, transparent 37.5px),
            linear-gradient(#e2e8f0 1px, transparent 1px) !important;
        background-size: 100% 100%, 100% 23px !important;
        border-radius: 12px !important;
        padding: 18px 18px 16px 46px !important;
        border: 2px solid #cbd5e1 !important;
        width: 100% !important;
        max-width: 680px !important;
        box-sizing: border-box !important;
        font-family: 'Patrick Hand', 'Kalam', cursive !important;
        color: #1e3a8a !important;
        font-size: 15px !important;
        line-height: 23px !important;
    }}
    .nb-title-h1 {{
        font-family: 'Kalam', cursive !important;
        font-size: 18px !important;
        font-weight: 700 !important;
        color: #1e1b4b !important;
        background: #fef9c3 !important;
        padding: 2px 10px !important;
        border-radius: 6px !important;
        display: inline-block !important;
        border-bottom: 2px dashed #eab308 !important;
        margin-bottom: 4px !important;
    }}
    .nb-subhead {{
        font-weight: 700 !important;
        color: #0369a1 !important;
        font-size: 15px !important;
        text-decoration: underline !important;
        margin-top: 6px !important;
        display: block !important;
    }}
    .nb-table {{
        border-collapse: collapse !important;
        table-layout: fixed !important;
        width: 100% !important;
        font-size: 13.5px !important;
        line-height: 18px !important;
        background: #ffffff !important;
        border: 1.5px solid #1e3a8a !important;
        margin: 6px 0 !important;
    }}
    .nb-table th, .nb-table td {{
        border: 1px solid #1e3a8a !important;
        padding: 5px 7px !important;
        text-align: left !important;
        vertical-align: top !important;
        overflow-wrap: break-word !important;
    }}
    .nb-table th {{ background: #e0f2fe !important; color: #0369a1 !important; text-align: center !important; }}
    .nb-table th:nth-child(1), .nb-table td:nth-child(1) {{ width: 28% !important; font-weight: 700 !important; }}
    .nb-table th:nth-child(2), .nb-table td:nth-child(2) {{ width: 32% !important; }}
    .nb-table th:nth-child(3), .nb-table td:nth-child(3) {{ width: 40% !important; }}
    .nb-keypoints-box {{
        border: 1.5px dashed #16a34a !important;
        background: #f0fdf4 !important;
        border-radius: 8px !important;
        padding: 6px 10px !important;
        margin-top: 6px !important;
        color: #14532d !important;
        font-size: 13.5px !important;
    }}
    .pyq-booklet {{
        background: #FDFBF7;
        color: #111827;
        border: 2px solid {active_theme['accent']};
        border-radius: 12px;
        padding: 18px 22px;
        margin: 10px 0;
    }}
</style>
"""
st.markdown(STUDIO_CSS, unsafe_allow_html=True)

# ================= API KEYS & SIDEBAR =================
groq_key = safe_get_secret("GROQ_API_KEY", None)
gemini_key = safe_get_secret("GEMINI_API_KEY", None)
gmail_app_password = safe_get_secret("GMAIL_APP_PASSWORD", None)

with st.sidebar:
    st.subheader("⚙️ Engine & Settings")
    ai_choice = st.radio("AI Provider:", ["Groq LPU (Fast)", "Google Gemini"], index=0)
    if ai_choice == "Groq LPU (Fast)":
        if not groq_key:
            groq_key = st.text_input("Groq API Key:", type="password", placeholder="gsk_...")
        if groq_key:
            st.success("● Groq Connected (LLM + Whisper Voice)")
        else:
            st.warning("Groq API Key add karein")
    else:
        if not gemini_key:
            gemini_key = st.text_input("Gemini API Key:", type="password")
        if gemini_key:
            genai.configure(api_key=gemini_key)
            st.success("● Gemini Connected")

    st.divider()
    st.caption("🟢 Anti-Sleep Heartbeat: Active")
    if not gmail_app_password:
        manual_pwd = st.text_input("Gmail App Password (SMTP):", type="password")
        if manual_pwd:
            st.session_state["manual_gmail_pwd"] = manual_pwd
    else:
        st.caption(f"📧 Auto-SMTP Active ({ADMIN_EMAIL})")
    st.divider()
    st.caption("Built by **Harsh Raj Soni**")

# ================= LIVE AI VOICE ORB COMPONENT (INDIAN TEACHER VOICE) =================
def render_live_voice_orb(speech_text, accent_color, auto_play=False, speak_trigger_id=0, title="🎙️ Live AI Teacher Voice"):
    safe_json_text = json.dumps(clean_speech_text(speech_text))
    auto_flag = "true" if auto_play else "false"
    orb_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        body {{
            margin: 0; padding: 0; background: transparent;
            font-family: 'Inter', -apple-system, sans-serif; color: #F9FAFB;
        }}
        .voice-shell {{
            background: linear-gradient(135deg, #111727 0%, #172136 100%);
            border: 1.5px solid {accent_color};
            border-radius: 16px;
            padding: 14px 18px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 16px;
            box-shadow: 0 8px 24px rgba(0,0,0,0.45);
        }}
        .orb-wrap {{
            display: flex;
            align-items: center;
            gap: 14px;
            cursor: pointer;
            user-select: none;
        }}
        .voice-orb {{
            width: 54px;
            height: 54px;
            border-radius: 50%;
            background: radial-gradient(circle at 30% 30%, #FFFFFF 0%, {accent_color} 55%, #0F172A 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 22px;
            box-shadow: 0 0 18px {accent_color};
            transition: transform 0.25s ease;
            flex-shrink: 0;
        }}
        .voice-orb:hover {{ transform: scale(1.07); }}
        .voice-orb.speaking {{
            animation: orbPulse 1.1s ease-in-out infinite;
        }}
        @keyframes orbPulse {{
            0%, 100% {{ transform: scale(1); box-shadow: 0 0 18px {accent_color}; }}
            50% {{ transform: scale(1.13); box-shadow: 0 0 34px {accent_color}, 0 0 50px rgba(255,255,255,0.25); }}
        }}
        .wave-bars {{
            display: flex;
            align-items: center;
            gap: 3px;
            height: 22px;
            margin-top: 4px;
        }}
        .bar {{
            width: 3px;
            height: 5px;
            background: {accent_color};
            border-radius: 3px;
            transition: height 0.2s ease;
        }}
        .speaking .bar {{ animation: waveAnim 0.7s ease-in-out infinite; }}
        .speaking .bar:nth-child(2) {{ animation-delay: 0.12s; }}
        .speaking .bar:nth-child(3) {{ animation-delay: 0.24s; }}
        .speaking .bar:nth-child(4) {{ animation-delay: 0.36s; }}
        .speaking .bar:nth-child(5) {{ animation-delay: 0.48s; }}
        @keyframes waveAnim {{
            0%, 100% {{ height: 5px; }}
            50% {{ height: 22px; }}
        }}
        .ctrl-row {{
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
        }}
        .v-btn {{
            background: #1E293B;
            color: #F8FAFC;
            border: 1px solid #334155;
            border-radius: 10px;
            padding: 7px 14px;
            font-size: 12.5px;
            font-weight: 700;
            cursor: pointer;
            transition: all 0.2s;
        }}
        .v-btn.primary {{
            background: {accent_color};
            color: #090B10;
            border-color: {accent_color};
        }}
        .v-btn:hover {{ filter: brightness(1.12); transform: translateY(-1px); }}
    </style>
    </head>
    <body>
    <div class="voice-shell" id="shell">
        <div class="orb-wrap" onclick="toggleSpeak()" title="Tap to Listen / Pause AI Teacher">
            <div class="voice-orb" id="orb">🎙️</div>
            <div>
                <div style="font-size:14.5px; font-weight:800; color:#FFFFFF;">{title}</div>
                <div id="statusTxt" style="font-size:12px; color:#CBD5E1; margin-top:2px;">Tap Orb to hear your AI Teacher speak live</div>
                <div class="wave-bars" id="waves">
                    <div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div>
                </div>
            </div>
        </div>
        <div class="ctrl-row">
            <button class="v-btn primary" onclick="speakNow()">🔊 Listen / Replay</button>
            <button class="v-btn" onclick="stopSpeak()">⏹️ Stop</button>
        </div>
    </div>
    <script>
        const speechText = {safe_json_text};
        const triggerId = {speak_trigger_id};
        let isSpeaking = false;

        function pickBestIndianVoice() {{
            const voices = window.speechSynthesis.getVoices() || [];
            const priorities = [
                v => v.lang === 'en-IN' && v.name.toLowerCase().includes('google'),
                v => v.lang === 'hi-IN' && v.name.toLowerCase().includes('google'),
                v => v.lang === 'en-IN',
                v => v.lang === 'hi-IN',
                v => v.name.toLowerCase().includes('india'),
                v => v.lang.startsWith('en')
            ];
            for (const rule of priorities) {{
                const found = voices.find(rule);
                if (found) return found;
            }}
            return voices[0] || null;
        }}

        function setVisualState(active, msg) {{
            isSpeaking = active;
            const orb = document.getElementById('orb');
            const shell = document.getElementById('shell');
            const st = document.getElementById('statusTxt');
            if (active) {{
                orb.classList.add('speaking');
                shell.classList.add('speaking');
                orb.innerText = '🗣️';
            }} else {{
                orb.classList.remove('speaking');
                shell.classList.remove('speaking');
                orb.innerText = '🎙️';
            }}
            if (msg) st.innerText = msg;
        }}

        function speakNow() {{
            if (!('speechSynthesis' in window)) {{
                setVisualState(false, 'Browser voice not supported on this device.');
                return;
            }}
            window.speechSynthesis.cancel();
            if (!speechText || speechText.trim().length === 0) {{
                setVisualState(false, 'Tap any question or ask a doubt below!');
                return;
            }}
            const utter = new SpeechSynthesisUtterance(speechText);
            const v = pickBestIndianVoice();
            if (v) utter.voice = v;
            utter.lang = v ? v.lang : 'en-IN';
            utter.rate = 0.96;
            utter.pitch = 1.02;
            utter.onstart = () => setVisualState(true, 'AI Teacher is speaking... (Tap Orb to stop)');
            utter.onend = () => setVisualState(false, 'Finished speaking. Tap Orb anytime to replay.');
            utter.onerror = () => setVisualState(false, 'Tap Listen button to start teacher voice.');
            window.speechSynthesis.speak(utter);
        }}

        function stopSpeak() {{
            if ('speechSynthesis' in window) window.speechSynthesis.cancel();
            setVisualState(false, 'Paused. Tap Orb to listen again.');
        }}

        function toggleSpeak() {{
            if (isSpeaking) stopSpeak();
            else speakNow();
        }}

        if ('speechSynthesis' in window) {{
            window.speechSynthesis.onvoiceschanged = function() {{}};
        }}

        if ({auto_flag} && speechText.length > 0) {{
            setTimeout(() => {{ try {{ speakNow(); }} catch(e) {{}} }}, 450);
        }}
    </script>
    </body>
    </html>
    """
    components.html(orb_html, height=102)

# ================= LIVE CBT COUNTDOWN TIMER COMPONENT =================
def render_cbt_timer(start_ts, duration_mins, accent_color):
    end_ts_ms = int((start_ts + duration_mins * 60) * 1000)
    timer_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        body {{ margin:0; padding:0; background:transparent; font-family:'JetBrains Mono', monospace; }}
        .t-box {{
            background: #141B2D;
            border: 1.5px solid {accent_color};
            border-radius: 12px;
            padding: 8px 16px;
            color: #FFFFFF;
            font-size: 18px;
            font-weight: 800;
            text-align: center;
            letter-spacing: 1px;
        }}
        .t-sub {{ font-family:'Inter', sans-serif; font-size: 10px; color: #94A3B8; letter-spacing: 0.8px; text-transform: uppercase; }}
    </style>
    </head>
    <body>
        <div class="t-box">
            <div class="t-sub">⏱️ Time Remaining</div>
            <div id="clock">--:--:--</div>
        </div>
        <script>
            const endMs = {end_ts_ms};
            function tick() {{
                const diff = Math.max(0, Math.floor((endMs - Date.now()) / 1000));
                const h = String(Math.floor(diff / 3600)).padStart(2, '0');
                const m = String(Math.floor((diff % 3600) / 60)).padStart(2, '0');
                const s = String(diff % 60).padStart(2, '0');
                const el = document.getElementById('clock');
                el.innerText = h + ':' + m + ':' + s;
                if (diff < 300) el.style.color = '#EF4444';
            }}
            tick();
            setInterval(tick, 1000);
        </script>
    </body>
    </html>
    """
    components.html(timer_html, height=62)

# ================= GROQ WHISPER SPEECH-TO-TEXT (LIVE VOICE DOUBTS) =================
def transcribe_student_voice(audio_file_obj):
    if not groq_key:
        return "ERROR: Voice-to-Text ke liye Groq API Key zaroori hai."
    try:
        client = Groq(api_key=groq_key)
        audio_bytes = audio_file_obj.getvalue()
        transcription = client.audio.transcriptions.create(
            file=("student_voice.wav", audio_bytes),
            model="whisper-large-v3-turbo",
            response_format="text"
        )
        return str(transcription).strip()
    except Exception as e:
        return f"ERROR: {str(e)}"

# ================= LIVE INTERNET PYQ SEARCH ENGINE (2015–2026) =================
def fetch_live_web_pyqs(exam_key, subject, year_label):
    clean_subj = re.sub(r"[^\w\s]", "", subject).strip()
    query = f"{exam_key} {year_label} {clean_subj} official question paper MCQ with answer"
    url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query)
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36"}
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=6) as resp:
            raw_html = resp.read().decode("utf-8", errors="ignore")
        snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', raw_html, flags=re.DOTALL)
        if not snippets:
            snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</div>', raw_html, flags=re.DOTALL)
        cleaned = []
        for s in snippets[:8]:
            txt = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s))).strip()
            if len(txt) > 25:
                cleaned.append(txt)
        if cleaned:
            return "\n".join(f"- {c}" for c in cleaned), len(cleaned)
    except Exception:
        pass
    return "", 0

# ================= AI QUERY ENGINE =================
def get_working_groq_models(client):
    preferred = [
        "openai/gpt-oss-120b",
        "llama-3.3-70b-versatile",
        "qwen/qwen3-32b",
        "openai/gpt-oss-20b",
        "llama-3.1-8b-instant",
        "gemma2-9b-it",
        "llama3-70b-8192"
    ]
    try:
        live = [
            m.id for m in client.models.list().data
            if not any(s in m.id.lower() for s in ["whisper", "tts", "guard", "vision", "embed", "playai"])
        ]
        if not live:
            return preferred
        ordered = [m for m in preferred if m in live]
        for m in live:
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
            res = genai.GenerativeModel("models/gemini-2.0-flash").generate_content([system_role + "\n\n" + user_prompt, image_input])
            if res and res.text:
                return res.text.strip()
        except Exception as e:
            return "API_ERROR: " + str(e)

    if "Groq" in ai_choice and groq_key:
        client = Groq(api_key=groq_key)
        last_err = ""
        for model_id in get_working_groq_models(client):
            try:
                comp = client.chat.completions.create(
                    model=model_id,
                    messages=[
                        {"role": "system", "content": system_role},
                        {"role": "user", "content": user_prompt}
                    ],
                    temperature=0.32,
                    frequency_penalty=0.55,
                    presence_penalty=0.45,
                    max_tokens=safe_tokens
                )
                txt = comp.choices[0].message.content.strip()
                if txt:
                    return re.sub(r"<think>.*?</think>", "", txt, flags=re.DOTALL).strip()
            except Exception as e:
                last_err = str(e)
                continue
        if gemini_key:
            try:
                genai.configure(api_key=gemini_key)
                res = genai.GenerativeModel("models/gemini-2.0-flash").generate_content(system_role + "\n\n" + user_prompt)
                if res and res.text:
                    return res.text.strip()
            except Exception:
                pass
        return "API_ERROR: " + last_err

    if gemini_key:
        try:
            genai.configure(api_key=gemini_key)
            res = genai.GenerativeModel("models/gemini-2.0-flash").generate_content(system_role + "\n\n" + user_prompt)
            if res and res.text:
                return res.text.strip()
        except Exception as e:
            return "API_ERROR: " + str(e)

    return "API_ERROR: Left sidebar khol kar Groq ya Gemini API Key enter karein."

# ================= AUTO-SMTP FEEDBACK =================
def send_auto_smtp_email(sender_name, student_email, stream_tag, rating_str, feedback_text, app_pwd):
    if not app_pwd:
        return False
    try:
        clean_pwd = app_pwd.replace(" ", "").strip()
        msg = MIMEMultipart("alternative")
        msg["From"] = f"Harsh's Lex & Tech Suite <{ADMIN_EMAIL}>"
        msg["To"] = ADMIN_EMAIL
        if student_email and "@" in student_email:
            msg["Reply-To"] = student_email
        msg["Subject"] = f"⭐ App Review ({rating_str.split(' ')[0]}) — {sender_name}"
        html_body = (
            f"<h3>New Review from {sender_name}</h3>"
            f"<p><b>Course:</b> {stream_tag}<br><b>Rating:</b> {rating_str}<br><b>Email:</b> {student_email or 'N/A'}</p>"
            f"<p><b>Message:</b><br>{feedback_text}</p>"
        )
        msg.attach(MIMEText(html_body, "html"))
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=10) as server:
            server.login(ADMIN_EMAIL, clean_pwd)
            server.sendmail(ADMIN_EMAIL, ADMIN_EMAIL, msg.as_string())
        return True
    except Exception:
        return False

def render_feedback_form(ctx="modal"):
    stars = st.radio(
        "Rating:",
        ["⭐⭐⭐⭐⭐ (5/5)", "⭐⭐⭐⭐ (4/5)", "⭐⭐⭐ (3/5)", "⭐⭐ (2/5)", "⭐ (1/5)"],
        horizontal=True,
        key=f"fb_s_{ctx}"
    )
    c1, c2 = st.columns(2)
    with c1:
        name = st.text_input("Aapka Naam:", placeholder="e.g. Aman Verma", key=f"fb_n_{ctx}")
    with c2:
        u_email = st.text_input("Email (Optional):", placeholder="student@gmail.com", key=f"fb_e_{ctx}")
    msg = st.text_area("Feedback / Bug / Suggestion:", height=85, key=f"fb_m_{ctx}")

    if st.button("🚀 Submit Feedback", key=f"fb_btn_{ctx}", use_container_width=True):
        sender = name.strip() or "Student"
        comment = msg.strip() or "Rated the app."
        tag = f"{st.session_state.current_course} • {st.session_state.current_semester}"
        st.session_state.feedback_list.insert(0, {
            "name": sender, "course": tag, "rating": stars.split(" ")[0],
            "message": comment, "time": time.strftime("%d %b, %I:%M %p")
        })
        st.session_state.feedback_popup_shown = True
        st.session_state.trigger_feedback_modal = False
        add_student_xp(40)

        pwd = gmail_app_password or st.session_state.get("manual_gmail_pwd", "")
        if pwd and send_auto_smtp_email(sender, u_email.strip(), tag, stars, comment, pwd):
            st.success(f"✅ Feedback directly `{ADMIN_EMAIL}` par send ho gaya (+40 XP)!")
        else:
            sub = urllib.parse.quote(f"App Feedback {stars.split(' ')[0]} from {sender}")
            body = urllib.parse.quote(f"Name: {sender}\nCourse: {tag}\nRating: {stars}\n\n{comment}")
            link = f"https://mail.google.com/mail/?view=cm&fs=1&to={ADMIN_EMAIL}&su={sub}&body={body}"
            st.success("✅ Review save ho gaya (+40 XP)!")
            st.markdown(f'<a href="{link}" target="_blank" style="color:{active_theme["accent"]}; font-weight:700;">📧 Send directly via Gmail ({ADMIN_EMAIL})</a>', unsafe_allow_html=True)

if hasattr(st, "dialog"):
    @st.dialog("⭐ Rate & Feedback — Harsh's Lex & Tech Suite")
    def open_feedback_modal():
        render_feedback_form("dlg")
else:
    def open_feedback_modal():
        with st.expander("⭐ Rate & Feedback", expanded=True):
            render_feedback_form("exp")

# ================= CONTENT GENERATORS =================
def sanitize_sheet_html(html_str):
    def trim_td(m):
        c = m.group(1).strip()
        if len(c) > 90:
            c = c[:85].rsplit(" ", 1)[0] + " etc."
        return f"<td>{c}</td>"
    html_str = re.sub(r"<td>(.*?)</td>", trim_td, html_str, flags=re.DOTALL)
    open_d, close_d = html_str.count("<div"), html_str.count("</div>")
    if open_d > close_d:
        html_str += "</div>" * (open_d - close_d)
    if "<table" in html_str and "</table" not in html_str:
        html_str += "</table>"
    return clean_html(html_str)

def generate_notes_sheets(topic, subject_name, course_title, sem_name, lang):
    sys_role = (
        f"You are an expert professor strictly teaching {course_title} -> {sem_name} -> {subject_name}. "
        "NEVER include unrelated subjects. Output EXACTLY 3 compact ruled notebook sheets separated by '===SHEET_SPLIT==='. "
        "Keep every table cell under 8 words. Start each sheet directly with <div class='register-wrap'>."
    )
    prompt = (
        f"Write 3 neat single-page lecture sheets for '{topic}' ({subject_name}, {sem_name}) in {lang}.\n"
        "TEMPLATE (repeat 3 times, separated by ===SHEET_SPLIT===):\n"
        "<div class=\"register-wrap\"><div class=\"notebook-sheet\">"
        "<div class=\"nb-title-h1\">" + topic + " [Page X]</div>"
        "<div style=\"font-size:11px; color:#64748b;\">" + sem_name + " • " + subject_name + "</div>"
        "<span class=\"nb-subhead\">1. Core Concept :</span><p style=\"margin:2px 0;\">[2 clear lines]</p>"
        "<span class=\"nb-subhead\">2. Comparison / Formula / Section Matrix :</span>"
        "<table class=\"nb-table\"><tr><th>Term</th><th>Rule / Section</th><th>Example</th></tr>"
        "<tr><td>Item 1</td><td>Detail</td><td>Example</td></tr>"
        "<tr><td>Item 2</td><td>Detail</td><td>Example</td></tr></table>"
        "<span class=\"nb-subhead\">3. Key Working / Ingredients :</span>"
        "<p style=\"margin:2px 0;\">• Point 1<br>• Point 2</p>"
        "<div class=\"nb-keypoints-box\"><b>✳ Exam Shortcut:</b> 1 crisp high-yield tip</div>"
        "</div></div>"
    )
    raw = execute_ai_query(sys_role, prompt, max_budget=2000)
    if raw.startswith("API_ERROR:"):
        st.error(raw)
        return []
    clean = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", raw.strip())
    sheets = [s.strip() for s in clean.split("===SHEET_SPLIT===") if s.strip()]
    if len(sheets) == 1 and clean.count('class="register-wrap"') > 1:
        sheets = [p.strip() for p in re.split(r'(?=<div\s+class=["\']register-wrap["\'])', clean) if p.strip()]
    return [sanitize_sheet_html(s) for s in sheets[:4]]

def generate_flashcards(topic, subject_name, course_title, sem_name):
    sys_p = (
        f"You are a memory coach strictly for {course_title} ({sem_name} - {subject_name}). "
        "Generate 6 UNIQUE flashcards using ONLY:\n===CARD===\nFRONT: [Max 12 words]\nBACK: [Max 22 words]\n===END==="
    )
    raw = execute_ai_query(sys_p, f"6 unique flashcards on {topic}", max_budget=1400)
    cards, seen = [], set()
    for blk in raw.split("===CARD==="):
        if len(cards) >= 6:
            break
        blk = blk.split("===END===")[0].strip()
        fm = re.search(r"FRONT:\s*(.+)", blk)
        bm = re.search(r"BACK:\s*(.+)", blk, re.DOTALL)
        if fm and bm:
            fr = fm.group(1).strip()
            norm = re.sub(r"[^a-z0-9]", "", fr.lower())
            if norm not in seen:
                seen.add(norm)
                cards.append({"front": fr, "back": bm.group(1).strip()})
    return cards

def parse_mcq_blocks(raw_text, default_tag="Exam Set", max_items=25):
    if not raw_text or raw_text.startswith("API_ERROR:"):
        return []
    questions, seen = [], set()
    for blk in raw_text.split("===Q_START==="):
        if len(questions) >= max_items:
            break
        blk = blk.split("===Q_END===")[0].strip()
        if not blk or "Q:" not in blk:
            continue
        tag_m = re.search(r"TAG:\s*(.+)", blk)
        q_m = re.search(r"Q:\s*(.+?)(?=\n\s*A:|\nA:)", blk, re.DOTALL)
        a_m = re.search(r"(?:^|\n)\s*A:\s*(.+)", blk)
        b_m = re.search(r"(?:^|\n)\s*B:\s*(.+)", blk)
        c_m = re.search(r"(?:^|\n)\s*C:\s*(.+)", blk)
        d_m = re.search(r"(?:^|\n)\s*D:\s*(.+)", blk)
        ans_m = re.search(r"(?:^|\n)\s*(?:ANS|ANSWER):\s*([A-Da-d])", blk, re.IGNORECASE)
        exp_m = re.search(r"(?:^|\n)\s*EXP:\s*(.+)", blk, re.DOTALL)

        if q_m and a_m and b_m and c_m and d_m:
            q_txt = q_m.group(1).strip()
            norm = re.sub(r"[^a-z0-9]", "", q_txt.lower())
            if not norm or norm in seen:
                continue
            seen.add(norm)

            oa = "A. " + re.sub(r"^[A-Da-d][\.\)]\s*", "", a_m.group(1).strip())
            ob = "B. " + re.sub(r"^[A-Da-d][\.\)]\s*", "", b_m.group(1).strip())
            oc = "C. " + re.sub(r"^[A-Da-d][\.\)]\s*", "", c_m.group(1).strip())
            od = "D. " + re.sub(r"^[A-Da-d][\.\)]\s*", "", d_m.group(1).strip())
            opts = [oa, ob, oc, od]
            ans_l = ans_m.group(1).upper() if ans_m else "A"
            correct_opt = {"A": oa, "B": ob, "C": oc, "D": od}.get(ans_l, oa)
            questions.append({
                "q_no": len(questions) + 1,
                "tag": tag_m.group(1).strip() if tag_m else default_tag,
                "question": q_txt,
                "options": opts,
                "correct_option": correct_opt,
                "explanation": exp_m.group(1).strip() if exp_m else "Standard concept applies."
            })
    return questions

def generate_mcqs(topic, course_title, sem_name, subject_name, count=15, difficulty_key=None, is_pyq=False, pyq_year="", web_context="", batch_num=1):
    diff_rule = DIFFICULTY_CONFIG.get(difficulty_key, {}).get("prompt_rule", "") if difficulty_key else ""
    subject_lock = (
        f"STRICT SUBJECT LOCK: Every single question MUST belong 100% to {course_title} -> {subject_name} ({sem_name}). "
        "NEVER ask questions from any other stream or subject."
    )
    section_focus = [
        "Core Definitions, Fundamental Principles & Direct Formulas/Sections",
        "Conceptual Application & Real Problem Solving / Numericals",
        "Assertion-Reason, Statement I/II & Match-the-Following Logic",
        "Tricky Exceptions, Diagrams/Graphs Interpretation & Edge Cases",
        "High-Yield Rank-Decider & Multi-Concept Integration"
    ][(batch_num - 1) % 5]

    if is_pyq:
        tag_lbl = f"{course_title.split(' ')[0]} {pyq_year}"
        web_block = f"\nLIVE INTERNET PYQ SNIPPETS FROM {pyq_year}:\n{web_context}\n" if web_context else ""
        mode_instruction = (
            f"Output {count} REAL, authentic Previous Year Questions that appeared in {course_title} ({pyq_year}) for {subject_name}. "
            f"If '{pyq_year}' is a range (2015–2026), tag each question with its exact exam year.{web_block}"
        )
    else:
        tag_lbl = f"Section {chr(64 + ((batch_num - 1) % 5) + 1)} • {difficulty_key.split(' ')[1] if difficulty_key else 'Standard'}"
        mode_instruction = f"Batch #{batch_num} Focus: {section_focus}. Scope: '{topic}'. {diff_rule} Do NOT repeat questions from earlier batches."

    sys_prompt = (
        f"You are the Official Chief Examiner for {course_title}. {subject_lock}\n"
        f"Output EXACTLY {count} unique MCQs using ONLY this block format (NO duplicates, NO JSON):\n\n"
        "===Q_START===\n"
        f"TAG: {tag_lbl}\n"
        "Q: [Question text]\n"
        "A: [Option A]\n"
        "B: [Option B]\n"
        "C: [Option C]\n"
        "D: [Option D]\n"
        "ANS: [A, B, C, or D]\n"
        "EXP: [Crisp 1-2 line solution]\n"
        "===Q_END==="
    )
    user_prompt = f"Subject: {subject_name} | Stage: {sem_name} | Scope: {topic}\n{mode_instruction}"
    raw = execute_ai_query(sys_prompt, user_prompt, max_budget=3200)
    if raw.startswith("API_ERROR:"):
        st.error(raw)
        return []
    return parse_mcq_blocks(raw, default_tag=tag_lbl, max_items=count)

def compile_full_cbt_paper(topic, course_title, sem_name, subject_name, target_count, difficulty_key):
    """Compiles a real 100-question (or chosen length) deduplicated CBT Exam Paper."""
    all_qs, seen = [], set()
    batch_sz = 20 if target_count >= 40 else target_count
    total_batches = (target_count + batch_sz - 1) // batch_sz

    prog = st.progress(0, text=f"Initializing Official {target_count}-Question CBT Exam Hall...")
    status = st.empty()

    for b in range(1, total_batches + 1):
        need = min(batch_sz, target_count - len(all_qs))
        if need <= 0:
            break
        sec_letter = chr(64 + ((b - 1) % 5) + 1)
        status.info(f"⚡ Preparing Section {sec_letter} (Batch {b}/{total_batches}) — {len(all_qs)}/{target_count} unique questions sealed...")
        chunk = generate_mcqs(
            topic=topic,
            course_title=course_title,
            sem_name=sem_name,
            subject_name=subject_name,
            count=need,
            difficulty_key=difficulty_key,
            is_pyq=False,
            batch_num=b
        )
        if chunk:
            for q in chunk:
                nm = re.sub(r"[^a-z0-9]", "", q["question"].lower())
                if nm not in seen:
                    seen.add(nm)
                    q["q_no"] = len(all_qs) + 1
                    all_qs.append(q)
        else:
            if all_qs:
                break
            else:
                prog.empty()
                status.empty()
                return []
        prog.progress(min(b / total_batches, 1.0), text=f"Compiled {len(all_qs)}/{target_count} Questions...")

    prog.empty()
    status.empty()
    return all_qs

def generate_teacher_result_speech(course_title, subject_name, level_name, score, max_score, correct, wrong, left, wrong_samples):
    sample_txt = "\n".join(f"- Q: {w['question'][:110]} | Correct: {w['correct_option']}" for w in wrong_samples[:4])
    sys_p = (
        "You are a warm, caring, real Indian mentor/teacher speaking directly to your student after checking their mock exam paper. "
        "Speak in natural conversational Hinglish (like a real teacher sitting with the student: warm, motivating, honest, zero robotic tone). "
        "Keep it around 80 to 110 words so it sounds awesome when spoken aloud via voice. Do NOT use markdown bullets or asterisks."
    )
    user_p = (
        f"Exam: {course_title} ({subject_name}), Level: {level_name}.\n"
        f"Score: {score} out of {max_score}. Correct: {correct}, Wrong: {wrong}, Unattempted: {left}.\n"
        f"Sample mistakes made by student:\n{sample_txt if sample_txt else 'Zero mistakes! Perfect score!'}\n\n"
        "Give a warm spoken result review, appreciate their effort, point out what concepts to revise from their mistakes, and invite them to tap the mic or any question to learn together."
    )
    res = execute_ai_query(sys_p, user_p, max_budget=400)
    if res.startswith("API_ERROR:"):
        return f"Bahut badhiya koshish ki aapne! {subject_name} ke is test mein aapka score {score} out of {max_score} raha, jisme {correct} sahi aur {wrong} galat huye. Jis bhi question mein doubt ho, us par tap kijiye ya mic se seedha mujhse puch lijiye, main bilkul aasan bhasha mein samjha dunga."
    return res

def ask_personal_voice_tutor(student_query, course_title, subject_name, sem_name, exam_summary_ctx):
    sys_p = (
        f"You are the student's warm, friendly personal Indian teacher for {course_title} ({sem_name} - {subject_name}). "
        "Talk strictly like a real human tutor speaking face-to-face in natural Hinglish—use simple everyday analogies, clear step-by-step logic, and encouraging phrases like 'Dekho beta', 'Bilkul simple hai', 'Exam mein bas itna yaad rakhna'. "
        "Keep replies clear and spoken-friendly (90–140 words) with NO markdown symbols, NO asterisks, and NO robotic lists so the live voice sounds 100% natural."
    )
    user_p = f"Exam Context: {exam_summary_ctx}\nStudent asks: {student_query}"
    res = execute_ai_query(sys_p, user_p, max_budget=600)
    if res.startswith("API_ERROR:"):
        return "Thoda network issue aa gaya, ek baar apni API key check karke dobara puchiye, main yahi hoon samjhane ke liye."
    return res

def generate_exam_predictor(course_title, sem_name, subject_name, units_str, goal_mode, prep_days):
    sys_prompt = (
        f"You are Chief Strategist strictly for {course_title} ({sem_name} - {subject_name}). "
        f"Syllabus Units: {units_str}. Goal: {goal_mode} in {prep_days} days. "
        "Output ALL 4 sections in exact order. Every predicted question MUST be on a DIFFERENT syllabus topic (ZERO repeats):\n\n"
        "===SCORING_UNITS===\n"
        "• [Unit 1]: [Weightage & why high-scoring]\n• [Unit 2]: [Weightage & why high-scoring]\n• [Unit 3]: [Weightage & why high-scoring]\n"
        "===DAY_PLAN===\n"
        f"• Day 1–2: [Units to master]\n• Mid Days: [PYQs & practice]\n• Final Days (up to Day {prep_days}): [Rapid revision & mock test]\n"
        "===EXAM_HACKS===\n"
        "• [3 crisp high-marks paper-attempt tricks]\n"
        "===PREDICTED_QS===\n"
        "Output 7 UNIQUE questions:\n"
        "===Q_ITEM===\nTYPE: [Long / Numerical / Case Law / High-Yield MCQ]\nPROB: [95% Very High / 90% Repeated]\n"
        "QUESTION: [Unique expected question]\nHINT: [Crisp 2-line model answer outline]\n===END_Q==="
    )
    raw = execute_ai_query(sys_prompt, f"Exam Predictor for {sem_name} {subject_name} ({course_title})", max_budget=2600)
    if raw.startswith("API_ERROR:"):
        st.error(raw)
        return None

    def ext(s_tok, e_tok=None):
        if s_tok not in raw:
            return ""
        p = raw.split(s_tok, 1)[1]
        return p.split(e_tok, 1)[0].strip() if (e_tok and e_tok in p) else p.strip()

    scoring = ext("===SCORING_UNITS===", "===DAY_PLAN===")
    plan = ext("===DAY_PLAN===", "===EXAM_HACKS===")
    hacks = ext("===EXAM_HACKS===", "===PREDICTED_QS===")
    qs_raw = ext("===PREDICTED_QS===")

    qs, seen = [], set()
    for blk in qs_raw.split("===Q_ITEM==="):
        if len(qs) >= 7:
            break
        blk = blk.split("===END_Q===")[0].strip()
        if "QUESTION:" not in blk:
            continue
        tm = re.search(r"TYPE:\s*(.+)", blk)
        pm = re.search(r"PROB:\s*(.+)", blk)
        qm = re.search(r"QUESTION:\s*(.+?)(?=\n\s*HINT:|\nHINT:|$)", blk, re.DOTALL)
        hm = re.search(r"HINT:\s*(.+)", blk, re.DOTALL)
        if qm:
            qt = qm.group(1).strip()
            norm = re.sub(r"[^a-z0-9]", "", qt.lower())
            if norm and norm not in seen:
                seen.add(norm)
                qs.append({
                    "type": tm.group(1).strip() if tm else "Expected Question",
                    "prob": pm.group(1).strip() if pm else "High Probability",
                    "question": qt,
                    "hint": hm.group(1).strip() if hm else "Write definition, key diagram/formula, and example."
                })

    return {
        "scoring_units": scoring or f"Focus on the core foundational units of {subject_name} ({sem_name}) for 65%+ direct marks.",
        "day_plan": plan or f"Divide {prep_days} days: First half core syllabus + notes, second half 2015–2026 PYQs & timed mocks.",
        "exam_hacks": hacks or "• Start with high-confidence questions.\n• Use diagrams, tables, formulas or Bare Act sections cleanly.",
        "questions": qs
    }

# ================= FEEDBACK AUTO-TRIGGER =================
if st.session_state.trigger_feedback_modal and not st.session_state.feedback_popup_shown:
    st.session_state.trigger_feedback_modal = False
    open_feedback_modal()

# Active Context References
course_obj = COURSE_DATABASE[st.session_state.current_course]
active_course = st.session_state.current_course
active_sem = st.session_state.current_semester
active_subj = st.session_state.current_subject
sem_subjects = course_obj["semesters"][active_sem]
subj_info = sem_subjects[active_subj]
ctx_uid = f"{active_course}_{active_sem}_{active_subj}"

# ==============================================================================
# MODE A: FULL-SCREEN CBT EXAM HALL PORTAL (ACTIVATES WHEN MOCK TEST STARTS!)
# ==============================================================================
if st.session_state.cbt_portal_mode == "exam" and st.session_state.cbt_questions:
    q_list = st.session_state.cbt_questions
    total_q = len(q_list)
    cur_idx = min(max(0, st.session_state.cbt_current_q), total_q - 1)
    qd = q_list[cur_idx]

    ans_count = sum(1 for v in st.session_state.cbt_answers.values() if v is not None)
    marked_count = len(st.session_state.cbt_marked)
    lvl_used = st.session_state.cbt_level_used
    lvl_col = DIFFICULTY_CONFIG.get(lvl_used, {}).get("badge_color", active_theme["accent"])

    # Exam Hall Top Header + Live Countdown Timer
    eh1, eh2, eh3 = st.columns([3.6, 1.4, 1.0])
    with eh1:
        st.markdown(clean_html(f"""
        <div class="cbt-hall-bar">
            <div>
                <div style="font-size:17px; font-weight:800; color:#FFFFFF;">🏛️ OFFICIAL CBT EXAM HALL — {course_obj['full_title']}</div>
                <div style="font-size:12px; color:#CBD5E1; margin-top:2px;">
                    Subject: <b>{active_subj}</b> ({active_sem}) • Level: <b style="color:{lvl_col};">{lvl_used}</b> • Total: <b>{total_q} Qs</b> (+4 / -1)
                </div>
            </div>
            <div class="studio-pills">
                <span class="pill-accent">🟢 Answered: {ans_count}/{total_q}</span>
                <span class="pill-tag">🟣 Marked: {marked_count}</span>
            </div>
        </div>
        """), unsafe_allow_html=True)
    with eh2:
        render_cbt_timer(st.session_state.cbt_start_ts, st.session_state.cbt_duration_mins, active_theme["accent"])
    with eh3:
        if st.button("✅ Submit Exam", key="cbt_top_submit", use_container_width=True):
            c_cnt = sum(1 for i, q in enumerate(q_list) if st.session_state.cbt_answers.get(i) == q["correct_option"])
            w_qs = [q for i, q in enumerate(q_list) if st.session_state.cbt_answers.get(i) and st.session_state.cbt_answers.get(i) != q["correct_option"]]
            w_cnt = len(w_qs)
            left_cnt = total_q - c_cnt - w_cnt
            score = (c_cnt * 4) - w_cnt
            with st.spinner("🎙️ AI Examiner checking your full paper & preparing live voice review..."):
                speech = generate_teacher_result_speech(
                    course_obj["full_title"], active_subj, lvl_used, score, total_q * 4, c_cnt, w_cnt, left_cnt, w_qs
                )
            st.session_state.cbt_ai_result_speech = speech
            st.session_state.cbt_active_speech = speech
            st.session_state.cbt_auto_speak_id += 1
            st.session_state.cbt_tutor_chat = [{"role": "teacher", "text": speech}]
            st.session_state.cbt_portal_mode = "result"
            add_student_xp(DIFFICULTY_CONFIG.get(lvl_used, {}).get("xp", 50))
            st.rerun()
        if st.button("🚪 Exit Hall", key="cbt_exit_btn", type="secondary", use_container_width=True):
            st.session_state.cbt_portal_mode = "lobby"
            st.rerun()

    # Main Split: Left = Active Question Workspace | Right = 1..100 Question Palette
    left_q, right_pal = st.columns([2.6, 1.15])

    with left_q:
        is_marked = cur_idx in st.session_state.cbt_marked
        mark_tag = " • 🟣 MARKED FOR REVIEW" if is_marked else ""
        st.markdown(clean_html(f"""
        <div class="q-card" style="border-left-color:{lvl_col}; min-height:145px;">
            <div class="q-meta">
                <span class="q-badge" style="border-color:{lvl_col}; color:{lvl_col};">Question {cur_idx + 1} of {total_q} • {qd['tag']}{mark_tag}</span>
                <span>Marks: +4 Correct / -1 Wrong</span>
            </div>
            <div class="q-body">{qd['question']}</div>
        </div>
        """), unsafe_allow_html=True)

        opts = qd["options"]
        prev_ans = st.session_state.cbt_answers.get(cur_idx, None)
        opt_idx = opts.index(prev_ans) if prev_ans in opts else None

        chosen_opt = st.radio(
            "Choose your answer:",
            options=opts,
            index=opt_idx,
            key=f"cbt_opt_q_{cur_idx}",
            label_visibility="collapsed"
        )
        st.session_state.cbt_answers[cur_idx] = chosen_opt

        st.write("")
        act1, act2, act3, act4 = st.columns([1.1, 1.3, 1.0, 1.4])
        with act1:
            if st.button("⬅️ Previous", disabled=(cur_idx == 0), type="secondary", use_container_width=True):
                st.session_state.cbt_current_q = max(0, cur_idx - 1)
                st.rerun()
        with act2:
            if st.button("🟣 Mark Review" if not is_marked else "Unmark Review", type="secondary", use_container_width=True):
                if is_marked:
                    st.session_state.cbt_marked.discard(cur_idx)
                else:
                    st.session_state.cbt_marked.add(cur_idx)
                st.rerun()
        with act3:
            if st.button("🧹 Clear", type="secondary", use_container_width=True):
                st.session_state.cbt_answers[cur_idx] = None
                st.rerun()
        with act4:
            if cur_idx < total_q - 1:
                if st.button("💾 Save & Next ➡️", use_container_width=True):
                    st.session_state.cbt_current_q = cur_idx + 1
                    st.rerun()
            else:
                if st.button("🏁 Finish & Evaluate", use_container_width=True):
                    c_cnt = sum(1 for i, q in enumerate(q_list) if st.session_state.cbt_answers.get(i) == q["correct_option"])
                    w_qs = [q for i, q in enumerate(q_list) if st.session_state.cbt_answers.get(i) and st.session_state.cbt_answers.get(i) != q["correct_option"]]
                    w_cnt = len(w_qs)
                    left_cnt = total_q - c_cnt - w_cnt
                    score = (c_cnt * 4) - w_cnt
                    with st.spinner("🎙️ AI Examiner checking your paper & preparing live voice feedback..."):
                        speech = generate_teacher_result_speech(
                            course_obj["full_title"], active_subj, lvl_used, score, total_q * 4, c_cnt, w_cnt, left_cnt, w_qs
                        )
                    st.session_state.cbt_ai_result_speech = speech
                    st.session_state.cbt_active_speech = speech
                    st.session_state.cbt_auto_speak_id += 1
                    st.session_state.cbt_tutor_chat = [{"role": "teacher", "text": speech}]
                    st.session_state.cbt_portal_mode = "result"
                    add_student_xp(DIFFICULTY_CONFIG.get(lvl_used, {}).get("xp", 50))
                    st.rerun()

    with right_pal:
        st.markdown(clean_html("""
        <div class="panel-box" style="padding:10px 14px; margin-bottom:8px;">
            <div style="font-size:13px; font-weight:800; color:#FFFFFF;">🔢 Question Palette</div>
            <div style="font-size:11px; color:#9CA3AF; margin-top:3px;">🟢 Answered &nbsp;|&nbsp; 🟣 Marked &nbsp;|&nbsp; ⚪ Left</div>
        </div>
        """), unsafe_allow_html=True)

        with st.container(height=390):
            cols_per_row = 5
            for row_start in range(0, total_q, cols_per_row):
                row_cols = st.columns(cols_per_row)
                for offset in range(cols_per_row):
                    q_i = row_start + offset
                    if q_i >= total_q:
                        break
                    with row_cols[offset]:
                        has_ans = st.session_state.cbt_answers.get(q_i) is not None
                        is_mk = q_i in st.session_state.cbt_marked
                        prefix = "🟣" if is_mk else ("🟢" if has_ans else "")
                        btn_type = "primary" if q_i == cur_idx else "secondary"
                        if st.button(f"{prefix}{q_i + 1}", key=f"pal_q_{q_i}", type=btn_type, use_container_width=True):
                            st.session_state.cbt_current_q = q_i
                            st.rerun()

# ==============================================================================
# MODE B: CBT RESULT + LIVE AI VOICE EXAMINER & INTERACTIVE PERSONAL TUTOR
# ==============================================================================
elif st.session_state.cbt_portal_mode == "result" and st.session_state.cbt_questions:
    q_list = st.session_state.cbt_questions
    total_q = len(q_list)
    c_cnt = sum(1 for i, q in enumerate(q_list) if st.session_state.cbt_answers.get(i) == q["correct_option"])
    w_cnt = sum(1 for i, q in enumerate(q_list) if st.session_state.cbt_answers.get(i) and st.session_state.cbt_answers.get(i) != q["correct_option"])
    left_cnt = total_q - c_cnt - w_cnt
    score = (c_cnt * 4) - w_cnt
    max_score = total_q * 4
    accuracy = int((c_cnt / (c_cnt + w_cnt)) * 100) if (c_cnt + w_cnt) > 0 else 0
    elapsed_mins = max(1, int((time.time() - st.session_state.cbt_start_ts) / 60)) if st.session_state.cbt_start_ts else 1
    lvl_used = st.session_state.cbt_level_used

    res_h1, res_h2 = st.columns([4.5, 1.3])
    with res_h1:
        st.markdown(clean_html(f"""
        <div class="cbt-hall-bar">
            <div>
                <div style="font-size:18px; font-weight:800; color:#FFFFFF;">🏆 CBT RESULT & LIVE AI VOICE TUTOR — {active_subj}</div>
                <div style="font-size:12px; color:#CBD5E1;">{course_obj['full_title']} ({active_sem}) • Level: <b>{lvl_used}</b> • Time Taken: <b>{elapsed_mins} min</b></div>
            </div>
        </div>
        """), unsafe_allow_html=True)
    with res_h2:
        st.write("")
        if st.button("🏠 Back to Main App", use_container_width=True):
            st.session_state.cbt_portal_mode = "lobby"
            st.rerun()

    # Result KPI Strip
    st.markdown(clean_html(f"""
    <div class="result-kpi-grid">
        <div class="kpi-card" style="border-color:{active_theme['accent']};">
            <div class="kpi-num" style="color:{active_theme['accent']};">{score} / {max_score}</div>
            <div class="kpi-lbl">Final Exam Score</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-num" style="color:#22C55E;">{c_cnt}</div>
            <div class="kpi-lbl">✔ Correct (+{c_cnt * 4})</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-num" style="color:#EF4444;">{w_cnt}</div>
            <div class="kpi-lbl">✖ Wrong (-{w_cnt})</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-num" style="color:#94A3B8;">{left_cnt}</div>
            <div class="kpi-lbl">⚪ Unattempted</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-num" style="color:#38BDF8;">{accuracy}%</div>
            <div class="kpi-lbl">🎯 Accuracy</div>
        </div>
    </div>
    """), unsafe_allow_html=True)

    # LIVE ANIMATED AI TEACHER VOICE ORB
    render_live_voice_orb(
        speech_text=st.session_state.cbt_active_speech or st.session_state.cbt_ai_result_speech,
        accent_color=active_theme["accent"],
        auto_play=True,
        speak_trigger_id=st.session_state.cbt_auto_speak_id,
        title="🎙️ Your Personal AI Teacher (Tap Orb to Listen / Pause)"
    )

    # Interactive Split: Left = Talk to AI Teacher (Voice Mic + Chat) | Right = Evaluated Paper & Tap-to-Explain
    tut_col, rev_col = st.columns([1.15, 1.55])

    exam_summary_ctx = (
        f"Exam: {course_obj['full_title']} ({active_subj}, {active_sem}), Level: {lvl_used}. "
        f"Score: {score}/{max_score}, Correct: {c_cnt}, Wrong: {w_cnt}, Accuracy: {accuracy}%."
    )

    with tut_col:
        st.markdown(clean_html("""
        <div class="panel-box" style="padding:12px 16px; margin-bottom:10px;">
            <div style="font-size:15px; font-weight:800; color:#FFFFFF;">🗣️ Talk to Your AI Teacher</div>
            <div style="font-size:12px; color:#9CA3AF;">Mic par tap karke apna doubt bolein ya niche type karein—Teacher turant voice mein samjhayega!</div>
        </div>
        """), unsafe_allow_html=True)

        # Native Voice Input (Groq Whisper STT) if supported by Streamlit version
        if hasattr(st, "audio_input"):
            voice_clip = st.audio_input("🎤 Tap Mic & Speak Your Doubt (Hindi / Hinglish / English)", key="tutor_mic_in")
            if voice_clip is not None:
                clip_hash = str(len(voice_clip.getvalue())) + "_" + str(hash(voice_clip.getvalue()[:64]))
                if clip_hash != st.session_state.last_audio_hash:
                    st.session_state.last_audio_hash = clip_hash
                    with st.spinner("🎧 Teacher listening & thinking..."):
                        spoken_q = transcribe_student_voice(voice_clip)
                    if not spoken_q.startswith("ERROR:"):
                        st.session_state.cbt_tutor_chat.append({"role": "student", "text": f"🎤 {spoken_q}"})
                        reply = ask_personal_voice_tutor(spoken_q, course_obj["full_title"], active_subj, active_sem, exam_summary_ctx)
                        st.session_state.cbt_tutor_chat.append({"role": "teacher", "text": reply})
                        st.session_state.cbt_active_speech = reply
                        st.session_state.cbt_auto_speak_id += 1
                        st.rerun()
                    else:
                        st.warning(spoken_q)

        # Quick 1-Tap Teacher Buttons
        qt1, qt2 = st.columns(2)
        with qt1:
            if st.button("💡 Meri Galtiyan Samjhao", key="qt_mistakes", type="secondary", use_container_width=True):
                wrong_list = [q["question"][:90] for i, q in enumerate(q_list) if st.session_state.cbt_answers.get(i) != q["correct_option"]][:3]
                q_text = f"Sir, mujhe meri galtiyan aur weak topics batao. Ye kuch questions galat/chhoot gaye: {wrong_list}"
                with st.spinner("🎙️ Teacher analyzing your mistakes..."):
                    reply = ask_personal_voice_tutor(q_text, course_obj["full_title"], active_subj, active_sem, exam_summary_ctx)
                st.session_state.cbt_tutor_chat.append({"role": "student", "text": "Sir, meri galtiyan aur weak topics samjhao."})
                st.session_state.cbt_tutor_chat.append({"role": "teacher", "text": reply})
                st.session_state.cbt_active_speech = reply
                st.session_state.cbt_auto_speak_id += 1
                st.rerun()
        with qt2:
            if st.button("🚀 Score Kaise Badhaun?", key="qt_improve", type="secondary", use_container_width=True):
                with st.spinner("🎙️ Teacher preparing your personal plan..."):
                    reply = ask_personal_voice_tutor("Sir, agle mock test mein apna score aur accuracy kaise badhaun?", course_obj["full_title"], active_subj, active_sem, exam_summary_ctx)
                st.session_state.cbt_tutor_chat.append({"role": "student", "text": "Sir, agle test mein score kaise badhaun?"})
                st.session_state.cbt_tutor_chat.append({"role": "teacher", "text": reply})
                st.session_state.cbt_active_speech = reply
                st.session_state.cbt_auto_speak_id += 1
                st.rerun()

        typed_q = st.text_input("Or type your doubt to Teacher:", placeholder="e.g. Sir Q.4 ka concept aasan example se samjhao...", key="tutor_text_q")
        if st.button("🔊 Ask Teacher (Voice Reply)", use_container_width=True) and typed_q.strip():
            with st.spinner("🎙️ Teacher explaining..."):
                reply = ask_personal_voice_tutor(typed_q.strip(), course_obj["full_title"], active_subj, active_sem, exam_summary_ctx)
            st.session_state.cbt_tutor_chat.append({"role": "student", "text": typed_q.strip()})
            st.session_state.cbt_tutor_chat.append({"role": "teacher", "text": reply})
            st.session_state.cbt_active_speech = reply
            st.session_state.cbt_auto_speak_id += 1
            st.rerun()

        # Live Conversation History
        with st.container(height=320):
            for msg in reversed(st.session_state.cbt_tutor_chat):
                if msg["role"] == "teacher":
                    st.markdown(clean_html(f'<div class="tutor-msg"><b>👨‍🏫 AI Teacher:</b><br>{msg["text"]}</div>'), unsafe_allow_html=True)
                else:
                    st.markdown(clean_html(f'<div class="student-msg"><b>🧑‍🎓 You:</b> {msg["text"]}</div>'), unsafe_allow_html=True)

    with rev_col:
        rf1, rf2 = st.columns([1.6, 1])
        with rf1:
            rev_filter = st.radio(
                "Filter Answer Sheet:",
                ["All", "✖ Wrong Only", "✔ Correct Only", "⚪ Unattempted"],
                horizontal=True,
                key="cbt_rev_flt",
                label_visibility="collapsed"
            )
        with rf2:
            rev_pg_sz = st.selectbox("Show / Page", [5, 10, 20], index=0, key="cbt_rev_sz", label_visibility="collapsed")

        filtered_indices = []
        for i, q in enumerate(q_list):
            u_a = st.session_state.cbt_answers.get(i)
            is_corr = (u_a == q["correct_option"])
            if rev_filter == "All":
                filtered_indices.append(i)
            elif rev_filter == "✖ Wrong Only" and u_a is not None and not is_corr:
                filtered_indices.append(i)
            elif rev_filter == "✔ Correct Only" and is_corr:
                filtered_indices.append(i)
            elif rev_filter == "⚪ Unattempted" and u_a is None:
                filtered_indices.append(i)

        tot_f = len(filtered_indices)
        tot_rp = max(1, (tot_f + rev_pg_sz - 1) // rev_pg_sz)
        cur_rp = min(st.session_state.cbt_review_page, tot_rp - 1)
        rs, re_i = cur_rp * rev_pg_sz, min((cur_rp + 1) * rev_pg_sz, tot_f)

        rp1, rp2, rp3 = st.columns([1, 2, 1])
        with rp1:
            if st.button("⬅️ Prev", disabled=(cur_rp == 0), key="rp_prev", type="secondary", use_container_width=True):
                st.session_state.cbt_review_page = max(0, cur_rp - 1)
                st.rerun()
        with rp2:
            st.markdown(f"<div style='text-align:center; padding-top:6px; font-size:12.5px;'><b>Showing {tot_f} Qs</b> • Page {cur_rp+1}/{tot_rp}</div>", unsafe_allow_html=True)
        with rp3:
            if st.button("Next ➡️", disabled=(cur_rp >= tot_rp - 1), key="rp_next", type="secondary", use_container_width=True):
                st.session_state.cbt_review_page = min(tot_rp - 1, cur_rp + 1)
                st.rerun()

        for q_i in filtered_indices[rs:re_i]:
            q = q_list[q_i]
            u_a = st.session_state.cbt_answers.get(q_i)
            is_c = (u_a == q["correct_option"])
            border_c = "#22C55E" if is_c else ("#94A3B8" if u_a is None else "#EF4444")
            status_lbl = "✔ Correct (+4)" if is_c else ("⚪ Left (0)" if u_a is None else "✖ Wrong (-1)")

            st.markdown(clean_html(f"""
            <div class="q-card" style="border-left-color:{border_c}; padding:12px 16px;">
                <div class="q-meta">
                    <span class="q-badge" style="border-color:{border_c}; color:{border_c};">Q.{q_i+1} • {status_lbl}</span>
                    <span>{q['tag']}</span>
                </div>
                <div style="font-size:14.5px; font-weight:600; color:#F9FAFB; margin-bottom:6px;">{q['question']}</div>
                <div style="font-size:12.5px; color:#CBD5E1;">
                    <b>Your Answer:</b> {u_a if u_a else 'Not Attempted'}<br>
                    <b>Official Key:</b> <span style="color:#22C55E;">{q['correct_option']}</span><br>
                    <b>Solution:</b> {q['explanation']}
                </div>
            </div>
            """), unsafe_allow_html=True)

            if st.button(f"🔊 Teacher Se Q.{q_i+1} Voice Mein Samjho", key=f"explain_voice_{q_i}", type="secondary", use_container_width=True):
                explain_prompt = (
                    f"Explain this question to your student warmly like a personal teacher in conversational Hinglish with a simple everyday analogy: "
                    f"Question: {q['question']} | Student picked: {u_a if u_a else 'Skipped'} | Correct Answer: {q['correct_option']} | Concept: {q['explanation']}"
                )
                with st.spinner(f"🎙️ Teacher preparing voice explanation for Q.{q_i+1}..."):
                    tutor_exp = ask_personal_voice_tutor(explain_prompt, course_obj["full_title"], active_subj, active_sem, exam_summary_ctx)
                st.session_state.cbt_tutor_chat.append({"role": "student", "text": f"Sir, Q.{q_i+1} voice mein samjhao."})
                st.session_state.cbt_tutor_chat.append({"role": "teacher", "text": tutor_exp})
                st.session_state.cbt_active_speech = tutor_exp
                st.session_state.cbt_auto_speak_id += 1
                st.rerun()

# ==============================================================================
# MODE C: MAIN ACADEMIC WORKSPACE (CLEAN STUDIO UI)
# ==============================================================================
else:
    xp = st.session_state.xp_points
    rank = get_student_rank(xp)
    streak = st.session_state.streak_days

    hdr_c1, hdr_c2 = st.columns([5, 1])
    with hdr_c1:
        st.markdown(clean_html(f"""
        <div class="studio-header">
            <div class="studio-brand">
                <span class="pulse-indicator"></span>
                <span>⚖️ Harsh's Lex & Tech Suite</span>
            </div>
            <div class="studio-pills">
                <span class="pill-tag">🔥 {streak}d Streak</span>
                <span class="pill-accent">⚡ {xp} XP • {rank}</span>
                <span class="pill-tag">{active_course} • {active_sem}</span>
            </div>
        </div>
        """), unsafe_allow_html=True)
    with hdr_c2:
        st.write("")
        if st.button("⭐ Rate", key="hdr_rate", use_container_width=True):
            open_feedback_modal()

    # 3-Dropdown Workspace Controller
    courses = list(COURSE_DATABASE.keys())
    c_col1, c_col2, c_col3 = st.columns([1, 1.15, 1.35])

    with c_col1:
        sel_course = st.selectbox("Course", courses, index=courses.index(active_course))
        if sel_course != active_course:
            st.session_state.current_course = sel_course
            first_sem = list(COURSE_DATABASE[sel_course]["semesters"].keys())[0]
            st.session_state.current_semester = first_sem
            st.session_state.current_subject = list(COURSE_DATABASE[sel_course]["semesters"][first_sem].keys())[0]
            reset_workspace_on_switch()
            save_user_memory()
            st.rerun()

    sems = list(course_obj["semesters"].keys())
    with c_col2:
        sel_sem = st.selectbox(course_obj["stage_label"], sems, index=sems.index(active_sem))
        if sel_sem != active_sem:
            st.session_state.current_semester = sel_sem
            st.session_state.current_subject = list(course_obj["semesters"][sel_sem].keys())[0]
            reset_workspace_on_switch()
            save_user_memory()
            st.rerun()

    subjs = list(sem_subjects.keys())
    with c_col3:
        sel_subj = st.selectbox("Subject", subjs, index=subjs.index(active_subj))
        if sel_subj != active_subj:
            st.session_state.current_subject = sel_subj
            reset_workspace_on_switch()
            save_user_memory()
            st.rerun()

    # 7-Pill Single-Row Navigation
    nav_items = [
        "🎯 Real CBT Mock",
        "📚 Real PYQs (2015–26)",
        "📝 Notes & Cards",
        "🔥 DPP Marathon",
        "🔮 Predictor",
        "🤖 Mentor & Tools",
        "⭐ Feedback"
    ]
    active_nav = st.radio("Workspace", nav_items, horizontal=True, label_visibility="collapsed")

    # ================= TAB 1: REAL CBT MOCK TEST LOBBY (100 Qs + LIVE VOICE TUTOR) =================
    if active_nav == "🎯 Real CBT Mock":
        st.markdown(clean_html(f"""
        <div class="panel-box" style="border-left:4px solid {active_theme['accent']};">
            <div style="font-size:17px; font-weight:800; color:#FFFFFF;">🏛️ Full-Scale CBT Exam Hall + Live AI Voice Tutor</div>
            <div style="font-size:12.5px; color:#CBD5E1; margin-top:3px;">
                Exam start hote hi portal poori tarah <b>Official CBT Exam Hall</b> mein transform ho jayega — Live Timer, 1–100 Question Palette, Paper Checking aur <b>Tap-to-Talk AI Teacher Voice</b> ke saath!
            </div>
        </div>
        """), unsafe_allow_html=True)

        m1, m2, m3 = st.columns([2.2, 1.4, 1.0])
        with m1:
            topic_opts = [f"Full {active_subj} ({active_sem})"] + subj_info["topics"]
            sel_mock_topic = st.selectbox("Exam Syllabus Scope", topic_opts, key=f"cbt_top_{ctx_uid}")
        with m2:
            mock_level = st.selectbox("Difficulty Level", list(DIFFICULTY_CONFIG.keys()), index=1, key=f"cbt_lvl_{ctx_uid}")
        with m3:
            mock_cnt = st.selectbox("Total Questions", [100, 50, 30, 15], index=0, key=f"cbt_cnt_{ctx_uid}")

        lvl_xp = DIFFICULTY_CONFIG[mock_level]["xp"]
        st.caption(f"⏱️ Exam Duration: **{mock_cnt} Minutes** | Marking: **+4 / -1** | Strict Subject Lock: **{active_subj} ({course_obj['full_title']})**")

        if st.button(f"🚀 Enter Full-Screen CBT Exam Hall ({mock_cnt} Qs • {mock_level.split(' ')[1]}) (+{lvl_xp} XP)", use_container_width=True):
            qs = compile_full_cbt_paper(
                topic=sel_mock_topic,
                course_title=course_obj["full_title"],
                sem_name=active_sem,
                subject_name=active_subj,
                target_count=mock_cnt,
                difficulty_key=mock_level
            )
            if qs:
                st.session_state.cbt_questions = qs
                st.session_state.cbt_answers = {}
                st.session_state.cbt_marked = set()
                st.session_state.cbt_current_q = 0
                st.session_state.cbt_start_ts = time.time()
                st.session_state.cbt_duration_mins = len(qs)
                st.session_state.cbt_level_used = mock_level
                st.session_state.cbt_topic_used = sel_mock_topic
                st.session_state.cbt_portal_mode = "exam"
                st.rerun()

        # Quick Resume if an exam was already loaded
        if st.session_state.cbt_questions:
            r1, r2 = st.columns(2)
            with r1:
                if st.button(f"▶️ Resume Loaded Exam ({len(st.session_state.cbt_questions)} Qs)", type="secondary", use_container_width=True):
                    st.session_state.cbt_portal_mode = "exam"
                    st.rerun()
            with r2:
                if st.session_state.cbt_ai_result_speech:
                    if st.button("🎙️ Open Last Result & AI Voice Tutor", type="secondary", use_container_width=True):
                        st.session_state.cbt_portal_mode = "result"
                        st.rerun()

    # ================= TAB 2: REAL INTERNET PYQs (2015–2026) =================
    elif active_nav == "📚 Real PYQs (2015–26)":
        p1, p2, p3, p4 = st.columns([1.4, 0.9, 0.9, 1.2])
        with p1:
            pyq_year = st.selectbox("Select Paper Year (2015–2026)", PYQ_YEARS, index=1, key=f"pyq_yr_{ctx_uid}")
        with p2:
            pyq_cnt = st.selectbox("Questions", [15, 30, 45], index=0, key=f"pyq_cnt_{ctx_uid}")
        with p3:
            pyq_pg_sz = st.selectbox("Qs/Page", [5, 10, 3], index=0, key=f"pyq_pg_{ctx_uid}")
        with p4:
            pyq_mode = st.selectbox("Display Mode", ["📝 Interactive OMR", "📄 Official Booklet"], key=f"pyq_md_{ctx_uid}")

        live_web = st.checkbox("🌐 Live Internet Fetch (Pull real 2015–2026 exam paper context from web)", value=True, key=f"pyq_web_{ctx_uid}")

        if st.button(f"📥 Load Real {course_obj['exam_search_key'].split(' ')[0]} {pyq_year} Paper — {active_subj} (+35 XP)", use_container_width=True):
            web_ctx, src_count = "", 0
            if live_web:
                with st.spinner(f"🌐 Searching internet for {course_obj['exam_search_key']} {pyq_year} ({active_subj}) real question papers..."):
                    web_ctx, src_count = fetch_live_web_pyqs(course_obj["exam_search_key"], active_subj, pyq_year)

            all_pyqs, seen = [], set()
            batch_sz = 15
            batches = (pyq_cnt + batch_sz - 1) // batch_sz
            bar = st.progress(0, text=f"Extracting official {pyq_year} questions...")
            for b in range(1, batches + 1):
                need = min(batch_sz, pyq_cnt - len(all_pyqs))
                if need <= 0:
                    break
                chunk = generate_mcqs(
                    topic=f"Official {pyq_year} {active_subj} Paper",
                    course_title=course_obj["full_title"],
                    sem_name=active_sem,
                    subject_name=active_subj,
                    count=need,
                    is_pyq=True,
                    pyq_year=pyq_year,
                    web_context=web_ctx,
                    batch_num=b
                )
                if chunk:
                    for q in chunk:
                        nm = re.sub(r"[^a-z0-9]", "", q["question"].lower())
                        if nm not in seen:
                            seen.add(nm)
                            q["q_no"] = len(all_pyqs) + 1
                            all_pyqs.append(q)
                else:
                    break
                bar.progress(min(b / batches, 1.0))
            bar.empty()

            if all_pyqs:
                st.session_state.pyq_questions = all_pyqs
                st.session_state.pyq_user_answers = {}
                st.session_state.pyq_submitted = False
                st.session_state.pyq_page = 0
                st.session_state.pyq_web_status = (
                    f"🌐 Live Web Grounded ({src_count} internet sources matched for {pyq_year})"
                    if src_count > 0 else f"📚 Verified {pyq_year} Official Archive Loaded"
                )
                add_student_xp(35)
                st.rerun()

        if st.session_state.pyq_questions:
            if st.session_state.pyq_web_status:
                st.caption(st.session_state.pyq_web_status)

            ql = st.session_state.pyq_questions
            tq = len(ql)
            tpg = max(1, (tq + pyq_pg_sz - 1) // pyq_pg_sz)
            cp = min(st.session_state.pyq_page, tpg - 1)
            si, ei = cp * pyq_pg_sz, min((cp + 1) * pyq_pg_sz, tq)

            pn1, pn2, pn3 = st.columns([1, 2.5, 1])
            with pn1:
                if st.button("⬅️ Prev", disabled=(cp == 0), key="pq_prev", use_container_width=True):
                    st.session_state.pyq_page = max(0, cp - 1)
                    st.rerun()
            with pn2:
                st.markdown(f"<div style='text-align:center; padding-top:6px; font-size:13px;'><b>{pyq_year} ({active_subj})</b> • Page {cp+1}/{tpg} (Q.{si+1}–{ei})</div>", unsafe_allow_html=True)
            with pn3:
                if st.button("Next ➡️", disabled=(cp >= tpg - 1), key="pq_next", use_container_width=True):
                    st.session_state.pyq_page = min(tpg - 1, cp + 1)
                    st.rerun()

            if pyq_mode == "📄 Official Booklet":
                parts = [f'<div class="pyq-booklet"><h4 style="margin:0 0 12px 0; color:#0F172A;">{course_obj["full_title"]} — {pyq_year} ({active_subj})</h4>']
                for idx in range(si, ei):
                    qd = ql[idx]
                    oh = "".join(f"<div style='margin:2px 0 2px 12px; font-size:13.5px;'>{o}</div>" for o in qd["options"])
                    parts.append(
                        f'<div style="border-bottom:1px dashed #CBD5E1; padding:10px 0;">'
                        f'<div style="font-size:14.5px; font-weight:700;">Q.{idx+1} [{qd["tag"]}]: {qd["question"]}</div>'
                        f'{oh}'
                        f'<details style="margin-top:6px; background:#F1F5F9; padding:5px 10px; border-radius:6px; font-size:13px; cursor:pointer;">'
                        f'<summary style="font-weight:700; color:#0284C7;">✔ Official Answer Key & Solution</summary>'
                        f'<div><b>Answer:</b> {qd["correct_option"]}<br><b>Explanation:</b> {qd["explanation"]}</div>'
                        f'</details></div>'
                    )
                parts.append("</div>")
                st.markdown(clean_html("\n".join(parts)), unsafe_allow_html=True)
            else:
                for idx in range(si, ei):
                    qd = ql[idx]
                    st.markdown(clean_html(f"""
                    <div class="q-card">
                        <div class="q-meta"><span class="q-badge">Q.{idx+1} • {qd['tag']}</span><span>Official PYQ (+4 / -1)</span></div>
                        <div class="q-body">{qd['question']}</div>
                    </div>
                    """), unsafe_allow_html=True)
                    opts = qd["options"]
                    prev = st.session_state.pyq_user_answers.get(idx, None)
                    oi = opts.index(prev) if prev in opts else None
                    sel = st.radio(f"PYQ {idx+1}", opts, index=oi, key=f"pq_r_{ctx_uid}_{idx}", label_visibility="collapsed")
                    st.session_state.pyq_user_answers[idx] = sel
                    if st.session_state.pyq_submitted:
                        corr = qd["correct_option"]
                        if sel == corr:
                            st.success(f"✔ Correct ({corr}) — {qd['explanation']}")
                        else:
                            st.error(f"✖ Official Key: {corr} — {qd['explanation']}")

                if st.button("📝 Submit PYQ Paper & Score", use_container_width=True):
                    st.session_state.pyq_submitted = True
                    add_student_xp(40)
                    st.rerun()

                if st.session_state.pyq_submitted:
                    cc = sum(1 for i, q in enumerate(ql) if st.session_state.pyq_user_answers.get(i) == q["correct_option"])
                    wc = sum(1 for i, q in enumerate(ql) if st.session_state.pyq_user_answers.get(i) and st.session_state.pyq_user_answers.get(i) != q["correct_option"])
                    st.info(f"📊 **{pyq_year} Score:** {(cc * 4) - wc} / {tq * 4}  |  ✔ Correct: {cc}  |  ✖ Wrong: {wc}")

    # ================= TAB 3: NOTES & 3D FLASHCARDS =================
    elif active_nav == "📝 Notes & Cards":
        sub_n1, sub_n2 = st.tabs(["📖 Handwritten Register Notes", "🃏 3D Flashcards & Short Tricks"])

        with sub_n1:
            nc1, nc2 = st.columns([2.5, 1])
            with nc1:
                nt_sel = st.selectbox("Select Topic", subj_info["topics"], key=f"nt_sel_{ctx_uid}")
                nt_cust = st.text_input("Or Type Custom Topic", placeholder=f"Any topic in {active_subj}...", key=f"nt_cust_{ctx_uid}")
            with nc2:
                nt_lang = st.selectbox("Language", ["Hinglish", "English", "Hindi"], key=f"nt_lang_{ctx_uid}")

            final_nt = nt_cust.strip() or nt_sel
            if st.button(f"✨ Generate Register Sheets — {active_subj} (+25 XP)", use_container_width=True):
                with st.spinner(f"Writing crisp register sheets for {final_nt}..."):
                    out = generate_notes_sheets(final_nt, active_subj, course_obj["full_title"], active_sem, nt_lang)
                    if out:
                        st.session_state.generated_gallery_sheets = out
                        st.session_state.active_sheet_index = 0
                        add_student_xp(25)
                        st.rerun()

            if st.session_state.generated_gallery_sheets:
                sh = st.session_state.generated_gallery_sheets
                ci = min(st.session_state.active_sheet_index, len(sh) - 1)
                g1, g2, g3 = st.columns([1, 2, 1])
                with g1:
                    if st.button("⬅️ Prev Sheet", disabled=(ci == 0), use_container_width=True):
                        st.session_state.active_sheet_index = max(0, ci - 1)
                        st.rerun()
                with g2:
                    st.markdown(f"<div style='text-align:center; padding-top:6px; font-weight:700;'>Sheet {ci+1} of {len(sh)}</div>", unsafe_allow_html=True)
                with g3:
                    if st.button("Next Sheet ➡️", disabled=(ci >= len(sh) - 1), use_container_width=True):
                        st.session_state.active_sheet_index = min(len(sh) - 1, ci + 1)
                        st.rerun()
                st.html(sh[ci])

        with sub_n2:
            fc1, fc2 = st.columns([2.3, 1])
            with fc1:
                fc_top = st.selectbox("Flashcard Topic", subj_info["topics"], key=f"fc_sel_{ctx_uid}")
            with fc2:
                st.write("")
                if st.button("⚡ Build 3D Cards (+30 XP)", use_container_width=True):
                    with st.spinner("Generating 3D flashcards & mnemonics..."):
                        st.session_state.flashcards_data = generate_flashcards(fc_top, active_subj, course_obj["full_title"], active_sem)
                        st.session_state.cheatsheet_text = execute_ai_query(
                            f"Memory coach for {active_subj}.",
                            f"Give 2 funny Desi Hinglish mnemonics / short tricks to memorize '{fc_top}' in 4 crisp bullets.",
                            max_budget=500
                        )
                        add_student_xp(30)
                    st.rerun()

            if st.session_state.flashcards_data:
                cards_html = ['<div class="flip-grid">']
                for i, c in enumerate(st.session_state.flashcards_data):
                    cards_html.append(
                        f'<div class="flip-card"><div class="flip-inner">'
                        f'<div class="flip-front"><div style="font-size:11px; color:{active_theme["accent"]}; font-weight:700; margin-bottom:6px;">CARD #{i+1} • HOVER TO FLIP ↻</div>'
                        f'<div style="font-size:14.5px; font-weight:700;">{c["front"]}</div></div>'
                        f'<div class="flip-back"><div style="font-size:11px; color:#FDE047; font-weight:700; margin-bottom:6px;">✔ ANSWER</div>'
                        f'<div style="font-size:13.5px;">{c["back"]}</div></div>'
                        f'</div></div>'
                    )
                cards_html.append("</div>")
                st.markdown(clean_html("".join(cards_html)), unsafe_allow_html=True)
            if st.session_state.cheatsheet_text:
                st.info(f"🧠 **Desi Memory Tricks:**\n\n{st.session_state.cheatsheet_text}")

    # ================= TAB 4: DPP MARATHON =================
    elif active_nav == "🔥 DPP Marathon":
        d1, d2, d3, d4 = st.columns([2, 1.2, 0.8, 0.8])
        with d1:
            dpp_top = st.selectbox("Chapter", subj_info["topics"], key=f"dpp_sel_{ctx_uid}")
        with d2:
            dpp_lvl = st.selectbox("Level", list(DIFFICULTY_CONFIG.keys()), index=1, key=f"dpp_lvl_{ctx_uid}")
        with d3:
            dpp_tot = st.selectbox("Total Qs", [15, 30, 60, 90], index=0, key=f"dpp_tot_{ctx_uid}")
        with d4:
            dpp_pg = st.selectbox("Qs/Page", [5, 10, 3], index=0, key=f"dpp_pg_{ctx_uid}")

        if st.button(f"🔥 Generate {dpp_tot}-Question DPP ({dpp_lvl.split(' ')[1]}) (+40 XP)", use_container_width=True):
            all_d, seen = [], set()
            bsz = 15
            btot = (dpp_tot + bsz - 1) // bsz
            bar = st.progress(0, text=f"Building {dpp_tot}-Q DPP for {active_subj}...")
            for b in range(1, btot + 1):
                need = min(bsz, dpp_tot - len(all_d))
                if need <= 0:
                    break
                ch = generate_mcqs(dpp_top, course_obj["full_title"], active_sem, active_subj, count=need, difficulty_key=dpp_lvl, batch_num=b)
                if ch:
                    for q in ch:
                        nm = re.sub(r"[^a-z0-9]", "", q["question"].lower())
                        if nm not in seen:
                            seen.add(nm)
                            q["q_no"] = len(all_d) + 1
                            all_d.append(q)
                else:
                    break
                bar.progress(min(b / btot, 1.0))
            bar.empty()
            if all_d:
                st.session_state.dpp_questions = all_d
                st.session_state.dpp_user_answers = {}
                st.session_state.dpp_submitted = False
                st.session_state.dpp_page = 0
                add_student_xp(40)
                st.rerun()

        if st.session_state.dpp_questions:
            dl = st.session_state.dpp_questions
            td = len(dl)
            tpg = max(1, (td + dpp_pg - 1) // dpp_pg)
            cp = min(st.session_state.dpp_page, tpg - 1)
            si, ei = cp * dpp_pg, min((cp + 1) * dpp_pg, td)

            dn1, dn2, dn3 = st.columns([1, 2.5, 1])
            with dn1:
                if st.button("⬅️ Prev", disabled=(cp == 0), key="dp_prev", use_container_width=True):
                    st.session_state.dpp_page = max(0, cp - 1)
                    st.rerun()
            with dn2:
                st.markdown(f"<div style='text-align:center; padding-top:6px; font-size:13px;'><b>DPP • {active_subj}</b> • Page {cp+1}/{tpg} (Q.{si+1}–{ei} of {td})</div>", unsafe_allow_html=True)
            with dn3:
                if st.button("Next ➡️", disabled=(cp >= tpg - 1), key="dp_next", use_container_width=True):
                    st.session_state.dpp_page = min(tpg - 1, cp + 1)
                    st.rerun()

            for idx in range(si, ei):
                qd = dl[idx]
                st.markdown(clean_html(f"""
                <div class="q-card">
                    <div class="q-meta"><span class="q-badge">DPP Q.{idx+1} • {qd['tag']}</span><span>+4 / -1</span></div>
                    <div class="q-body">{qd['question']}</div>
                </div>
                """), unsafe_allow_html=True)
                opts = qd["options"]
                prev = st.session_state.dpp_user_answers.get(idx, None)
                oi = opts.index(prev) if prev in opts else None
                sel = st.radio(f"DPP {idx+1}", opts, index=oi, key=f"dp_r_{ctx_uid}_{idx}", label_visibility="collapsed")
                st.session_state.dpp_user_answers[idx] = sel
                if st.session_state.dpp_submitted:
                    corr = qd["correct_option"]
                    if sel == corr:
                        st.success(f"✔ Correct ({corr}) — {qd['explanation']}")
                    else:
                        st.error(f"✖ Key: {corr} — {qd['explanation']}")

            if st.button("📝 Submit DPP & Score", use_container_width=True):
                st.session_state.dpp_submitted = True
                st.rerun()

            if st.session_state.dpp_submitted:
                cc = sum(1 for i, q in enumerate(dl) if st.session_state.dpp_user_answers.get(i) == q["correct_option"])
                wc = sum(1 for i, q in enumerate(dl) if st.session_state.dpp_user_answers.get(i) and st.session_state.dpp_user_answers.get(i) != q["correct_option"])
                st.info(f"📊 **DPP Score:** {(cc * 4) - wc} / {td * 4}  |  ✔ Correct: {cc}  |  ✖ Wrong: {wc}")

    # ================= TAB 5: EXAM PREDICTOR =================
    elif active_nav == "🔮 Predictor":
        pr1, pr2 = st.columns([2.2, 1])
        with pr1:
            goal = st.selectbox("Strategy Mode", [
                "🚀 Sure-Shot Pass & 75%+ High-Scoring Blueprint",
                "👑 Topper / High-Ranker Complete Blueprint",
                "⚡ Last-Minute 3-Day Rapid Revision"
            ], key=f"pr_g_{ctx_uid}")
        with pr2:
            days = st.selectbox("Days Left", [3, 7, 15, 30], index=1, key=f"pr_d_{ctx_uid}")

        if st.button(f"🔮 Predict Top 7 Unique Questions — {active_subj} (+35 XP)", use_container_width=True):
            with st.spinner(f"Analyzing {active_sem} {active_subj} syllabus..."):
                res = generate_exam_predictor(course_obj["full_title"], active_sem, active_subj, subj_info["units"], goal, days)
                if res:
                    st.session_state.predictor_result = res
                    add_student_xp(35)
                    st.rerun()

        if st.session_state.predictor_result:
            res = st.session_state.predictor_result
            st.info(f"**📊 High-Weightage Scoring Units ({active_subj}):**\n\n{res['scoring_units']}")
            for i, pq in enumerate(res["questions"]):
                st.markdown(clean_html(f"""
                <div class="q-card">
                    <div class="q-meta"><span class="q-badge">Q.{i+1} • {pq['type']}</span><span>{pq['prob']}</span></div>
                    <div class="q-body" style="margin-bottom:6px;">{pq['question']}</div>
                    <div style="font-size:13px; color:#D1D5DB; background:#181E2C; padding:8px 12px; border-radius:8px;"><b>💡 Model Hint:</b> {pq['hint']}</div>
                </div>
                """), unsafe_allow_html=True)
            rc1, rc2 = st.columns(2)
            with rc1:
                st.success(f"**🗓️ {days}-Day Roadmap:**\n\n{res['day_plan']}")
            with rc2:
                st.warning(f"**✍️ Examiner Scoring Hacks:**\n\n{res['exam_hacks']}")

    # ================= TAB 6: MENTOR & TOOLS (WITH LIVE VOICE TUTOR) =================
    elif active_nav == "🤖 Mentor & Tools":
        tool_tabs = ["🎙️ AI Voice Tutor", "⚖️ Bare Acts / Formulas", "📖 Official Syllabus"]
        if "BCA" in active_course or "Python" in active_subj:
            tool_tabs.append("💻 Python Code Lab")

        tabs_ui = st.tabs(tool_tabs)

        with tabs_ui[0]:
            if st.session_state.cbt_active_speech:
                render_live_voice_orb(
                    speech_text=st.session_state.cbt_active_speech,
                    accent_color=active_theme["accent"],
                    auto_play=True,
                    speak_trigger_id=st.session_state.cbt_auto_speak_id,
                    title="🎙️ Personal AI Tutor Voice (Tap to Listen)"
                )

            if hasattr(st, "audio_input"):
                m_voice = st.audio_input("🎤 Tap Mic to Ask Your Teacher by Voice:", key=f"mt_mic_{ctx_uid}")
                if m_voice is not None:
                    vh = str(len(m_voice.getvalue())) + "_" + str(hash(m_voice.getvalue()[:64]))
                    if vh != st.session_state.last_audio_hash:
                        st.session_state.last_audio_hash = vh
                        with st.spinner("🎧 Teacher listening..."):
                            sp = transcribe_student_voice(m_voice)
                        if not sp.startswith("ERROR:"):
                            ans = ask_personal_voice_tutor(sp, course_obj["full_title"], active_subj, active_sem, f"Studying {active_subj}")
                            st.session_state.cbt_active_speech = ans
                            st.session_state.cbt_auto_speak_id += 1
                            add_student_xp(20)
                            st.info(f"**🎤 You asked:** {sp}\n\n**👨‍🏫 Teacher:** {ans}")
                        else:
                            st.warning(sp)

            q_in = st.text_input(f"Or type your doubt in {active_subj} ({active_sem}):", key=f"mt_q_{ctx_uid}")
            q_img = st.file_uploader("Upload question photo (Optional):", type=["png", "jpg", "jpeg"], key=f"mt_img_{ctx_uid}")
            pil_img = Image.open(q_img) if q_img else None
            if st.button("🔊 Ask Teacher (Text + Live Voice Reply) (+20 XP)", use_container_width=True):
                if q_in.strip() or pil_img:
                    with st.spinner("🎙️ Teacher explaining..."):
                        if pil_img:
                            ans = execute_ai_query(
                                f"You are a warm Indian teacher for {course_obj['full_title']} ({active_subj}). Explain step-by-step in simple Hinglish without markdown symbols.",
                                q_in or "Solve and explain the question in this image like a personal teacher.",
                                max_budget=1200,
                                image_input=pil_img
                            )
                        else:
                            ans = ask_personal_voice_tutor(q_in.strip(), course_obj["full_title"], active_subj, active_sem, f"Studying {active_subj}")
                        st.session_state.cbt_active_speech = ans
                        st.session_state.cbt_auto_speak_id += 1
                        add_student_xp(20)
                        st.markdown(clean_html(f'<div class="tutor-msg"><b>👨‍🏫 AI Teacher:</b><br>{ans}</div>'), unsafe_allow_html=True)
                        st.rerun()

        with tabs_ui[1]:
            if "Law" in active_course:
                with st.expander("⚔️ BNS / BNSS / BSA (2023) vs Old IPC / CrPC / IEA Mapper", expanded=True):
                    st.markdown("""
                    * **Common Intention:** `Sec 3(5) BNS` ⬅️ *Sec 34 IPC*
                    * **Private Defence:** `Sec 34–44 BNS` ⬅️ *Sec 96–106 IPC*
                    * **Murder Punishment:** `Sec 103 BNS` ⬅️ *Sec 302 IPC*
                    * **Zero FIR / e-FIR:** `Sec 173 BNSS` ⬅️ *Sec 154 CrPC*
                    * **Anticipatory Bail:** `Sec 482 BNSS` ⬅️ *Sec 438 CrPC*
                    * **Dying Declaration:** `Sec 26(a) BSA` ⬅️ *Sec 32(1) IEA*
                    * **Electronic Records:** `Sec 61 & 63 BSA` ⬅️ *Sec 65B IEA*
                    """)
                bq = st.text_input("Search Bare Act Section / Article / Maxim:", placeholder="e.g. Article 21 / Section 103 BNS", key=f"ba_{ctx_uid}")
                if st.button("Read Bare Act & Case Laws", use_container_width=True) and bq.strip():
                    with st.spinner("Fetching statutory text..."):
                        st.info(execute_ai_query("Indian Legal Encyclopedia.", f"Explain concisely with landmark SC judgments: {bq}", max_budget=1000))
            else:
                fq = st.text_input("Chapter for Instant Formula / Key-Points Sheet:", value=f"{active_subj} ({active_sem})", key=f"fm_{ctx_uid}")
                if st.button("⚡ Generate Formula Cheat-Sheet", use_container_width=True):
                    with st.spinner("Building formula sheet..."):
                        st.info(execute_ai_query(f"Senior faculty for {course_obj['full_title']}.", f"Give a clean bulleted formula & shortcut sheet for {fq}", max_budget=1200))

        with tabs_ui[2]:
            st.markdown(f"**{course_obj['full_title']} — {active_sem}**")
            for sk, sv in sem_subjects.items():
                with st.expander(f"{sk}", expanded=(sk == active_subj)):
                    st.write(sv["units"])

        if len(tabs_ui) == 4:
            with tabs_ui[3]:
                b1, b2 = st.columns(2)
                with b1:
                    if st.button("➕ Add Cell", use_container_width=True):
                        st.session_state.notebook_cells.append({"id": len(st.session_state.notebook_cells) + 1, "code": "# Python code\n", "output": "", "error": ""})
                        st.rerun()
                with b2:
                    if st.button("🧹 Clear Outputs", use_container_width=True):
                        for cell in st.session_state.notebook_cells:
                            cell["output"], cell["error"] = "", ""
                        st.rerun()
                for cell in st.session_state.notebook_cells:
                    ce, ca = st.columns([8.5, 1.5])
                    with ce:
                        cell["code"] = st.text_area(f"Cell {cell['id']}", value=cell["code"], height=100, label_visibility="collapsed")
                    with ca:
                        r_b = st.button("▶️ Run", key=f"run_{cell['id']}", use_container_width=True)
                        f_b = st.button("✨ Fix", key=f"fix_{cell['id']}", use_container_width=True)
                    if r_b:
                        buf = io.StringIO()
                        try:
                            with contextlib.redirect_stdout(buf):
                                exec(cell["code"], {})
                            cell["output"], cell["error"] = buf.getvalue() or "[Executed with no output]", ""
                        except Exception as ex:
                            cell["output"], cell["error"] = "", str(ex)
                    if f_b:
                        cell["output"], cell["error"] = execute_ai_query("Explain and fix this Python code cleanly.", cell["code"], max_budget=800), ""
                    if cell["output"]:
                        st.code(cell["output"])
                    if cell["error"]:
                        st.error(cell["error"])

    # ================= TAB 7: FEEDBACK =================
    elif active_nav == "⭐ Feedback":
        fc1, fc2 = st.columns([1.5, 1])
        with fc1:
            render_feedback_form("main")
        with fc2:
            st.markdown(clean_html(f"""
            <div class="panel-box">
                <div style="font-weight:700; color:{active_theme['accent']}; margin-bottom:6px;">📬 Developer Contact</div>
                <div style="font-size:13.5px;"><b>Harsh Raj Soni</b><br><code>{ADMIN_EMAIL}</code></div>
            </div>
            """), unsafe_allow_html=True)
            if st.session_state.feedback_list:
                st.caption("Recent Reviews")
                for it in st.session_state.feedback_list[:4]:
                    st.markdown(f"**{it['name']}** {it['rating']} — *{it['message']}*")
