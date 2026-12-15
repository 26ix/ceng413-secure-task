# 🛡️ SecureTask Manager (CENG413)

A lightweight, security-hardened task management web application built with **Python (Flask)** and **SQLite3**, developed for **CENG413 – Software Quality Standards** and integrated with **VibeHub**.

## ✨ Key Features & Quality Standards (ISO/IEC 25010)
- **Task Lifecycle Management:** Create tasks, assign priority levels (`High`, `Medium`, `Low`), and mark tasks as `Done`.
- **OWASP Top 10 Security Controls:**
  - **XSS Protection:** Server-side input sanitization using `html.escape()` so malicious scripts like `<script>alert(1)</script>` are rendered safely as text.
  - **SQL Injection Prevention:** Parameterized SQLite queries (`?` placeholders) across all database operations.
  - **Input Validation & Hardening:** Enforced title length constraints, priority allow-listing, environment-based `SECRET_KEY`, and `debug=False`.

## 🧪 Automated Testing
Unit and security tests are implemented in `test_app.py` using Python's `unittest` framework:

```bash
pip install -r requirements.txt
python -m unittest -v test_app.py
python app.py
