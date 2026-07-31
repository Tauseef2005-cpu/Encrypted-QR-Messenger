# ⚡ Encrypted QR Messenger

[![Python Version](https://img.shields.io/badge/Python-3.9%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.31%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Security](https://img.shields.io/badge/Encryption-AES--256--PBKDF2-green?logo=letsencrypt&logoColor=white)](https://cryptography.io/)
[![License](https://img.shields.io/badge/License-MIT-purple.svg)](LICENSE)

A production-ready, security-hardened Python web application built with Streamlit. **Encrypted QR Messenger** allows users to securely encrypt confidential text messages and multi-format files into custom-styled, password-protected QR codes.

---

## 🎯 Key Features

- **🔒 Zero-Knowledge Storage**: Neither plaintext secrets, raw user passwords, nor unencrypted files are ever saved to disk or database.
- **🛡️ High-Grade AES-256 Cryptography**: Utilizes **PBKDF2-HMAC-SHA256** key derivation (100,000 iterations), custom salts, and **Fernet symmetric ciphers**.
- **📂 Multi-Format File Attachments**: Encrypt text alongside Images (`PNG`, `JPG`, `WEBP`, `GIF`), Documents (`PDF`, `DOCX`, `XLSX`, `PPTX`), Archives (`ZIP`, `RAR`), Video (`MP4`, `AVI`, `MOV`), and Audio (`MP3`, `WAV`).
- **🔥 One-Time View (Auto-Burn)**: Set auto-destroy policies that permanently wipe encrypted payloads from storage immediately after first decryption.
- **⌛ Expiration & Threshold Controls**: Define custom expiration dates/times, maximum view limits, and maximum download limits.
- **🎨 High-Res Custom QR Styling**: Customize foreground/background colors, embed custom logo badges in the QR center, and export as **PNG**, **SVG**, or **PDF**.
- **📷 Multi-Mode QR Decoder**: Unlock packages via webcam scanning, image upload (`pyzbar`/`OpenCV`), or direct URL parameters (`?id=UUID`).
- **📊 Real-Time Security Dashboard**: Interactive system metrics, disk usage progress, status distributions, and live security access event logs.
- **📜 Vault Management**: Search, filter, redownload QR codes, and manually burn or delete packages.
- **⚙ Backup & Maintenance**: One-click SQLite database export/import and temporary cache cleaning.

---

## 🔒 Security Architecture

```
User Input (Secret Text + Files + Password)
                 │
                 ▼
 1. Generate 16-byte random salt & SHA-256 Auth Hash
 2. Derive 256-bit AES Key via PBKDF2 (100,000 iterations)
 3. Base64-pack payload JSON bundle
 4. Encrypt bundle using Fernet Cipher
                 │
                 ▼
 Save Encrypted Payload (.enc) to Storage
                 │
                 ▼
 Generate QR Code (Encodes ONLY URL + Unique UUID)
                 │
                 ▼
 Scanning User enters Password -> Decrypt in-memory
```

---

## 📦 Project Structure

```
Encrypted-QR-Messenger/
├── app.py                      # Main App & Landing Page / Navigation Router
├── requirements.txt            # Dependency specification
├── README.md                   # Comprehensive documentation
├── LICENSE                     # MIT License
├── .gitignore                  # Exclusions for database, uploads, and keys
│
├── pages/                      # Streamlit Multi-Page Directory
│   ├── 1_🔐_Generate_QR.py     # Encryption & Custom QR Generator
│   ├── 2_📷_Scan_QR.py         # Scanner, URL Router & Decryption Portal
│   ├── 3_📊_Dashboard.py        # Analytics & Access Event Logs
│   ├── 4_📜_History.py          # Message Vault, Filtering & Management
│   └── 5_⚙_Settings.py         # Backup, Restore & Maintenance
│
├── core/                       # Modular Logic Layer
│   ├── encryption.py           # PBKDF2-HMAC-SHA256 & AES-256 Fernet Encryption
│   ├── decryption.py           # Key re-derivation & Payload Unpacking
│   ├── qr_generator.py        # Custom QR Code Builder (PNG/SVG/PDF)
│   ├── qr_scanner.py          # PyZbar & OpenCV QR Decoding Engine
│   ├── database.py            # SQLite ORM & Query Layer
│   ├── storage.py             # File System Management & Auto-Clean
│   ├── auth.py                # Password Hashing & Verification
│   ├── validators.py          # Format, Password & Expiration Validation
│   └── utils.py               # Formatting, ZIP Packaging & CSS Injector
│
├── database/                   # SQLite Storage (.db)
├── uploads/                    # Temporary staging
├── encrypted/                  # Stored AES-256 payload packages (.enc)
├── generated_qr/               # Generated QR code image storage
├── temp/                       # Decryption buffer
└── assets/                     # UI Assets & Styling
    └── css/
        └── style.css           # Glassmorphism & Cyberpunk CSS Theme
```

---

## 💻 Local Installation & Setup

### Prerequisites
- Python 3.9 or higher installed.

### Step 1: Clone Repository
```bash
git clone https://github.com/your-username/Encrypted-QR-Messenger.git
cd Encrypted-QR-Messenger
```

### Step 2: Create Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux / MacOS
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Run Application
```bash
streamlit run app.py
```
Open your browser and navigate to `http://localhost:8501`.

---

## 🚀 Streamlit Community Cloud Deployment

1. **Push to GitHub**: Push your repository to GitHub (ensure `.gitignore` excludes `.db` and `.enc` files).
2. **Deploy on Streamlit Cloud**:
   - Go to [share.streamlit.io](https://share.streamlit.io/).
   - Click **New app**.
   - Select your repository, branch (`main`), and set Main file path to `app.py`.
   - Click **Deploy**.

---

## 🛡️ License

Distributed under the MIT License. See [LICENSE](LICENSE) for more details.
