# Data Directory

BrainBytes Version 1 keeps student session data in **Streamlit session state** (`st.session_state`) so your data stays private and resets when you close the browser tab.

By default, uploaded images and PDFs are processed **strictly in memory** and are **never permanently saved** to disk.

This folder is reserved for future upgrades, such as:
- Adding an optional SQLite or PostgreSQL database for long-term student history.
- Storing anonymized sample problem sets for offline practice.
- Exporting anonymized learning progress reports.

> **Privacy note:** Do not place personal student files, API keys, or `.db` files into Git. `.gitignore` already excludes `data/*.db`, `data/*.sqlite*`, and `data/uploads/`.
