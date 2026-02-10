# import sqlite3
# import os
# from datetime import datetime

# BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# DB_PATH = os.path.join(BASE_DIR, "data", "company.db")

# def get_db():
#     return sqlite3.connect(DB_PATH)

# def init_db():
#     conn = get_db()
#     cur = conn.cursor()

#     cur.execute("""
#     CREATE TABLE IF NOT EXISTS company_attributes (
#         company TEXT,
#         attribute TEXT,
#         value TEXT,
#         updated_at TEXT,
#         PRIMARY KEY (company, attribute)
#     )
#     """)

#     conn.commit()
#     conn.close()

# def save_results(results):
#     conn = get_db()
#     cur = conn.cursor()

#     for company, attrs in results.items():
#         for attr, value in attrs.items():
#             cur.execute("""
#             INSERT INTO company_attributes (company, attribute, value, updated_at)
#             VALUES (?, ?, ?, ?)
#             ON CONFLICT(company, attribute)
#             DO UPDATE SET
#                 value=excluded.value,
#                 updated_at=excluded.updated_at
#             """, (
#                 company,
#                 attr,
#                 str(value),
#                 datetime.utcnow().isoformat()
#             ))

#     conn.commit()
#     conn.close()

# def fetch_all():
#     conn = get_db()
#     cur = conn.cursor()
#     cur.execute("SELECT company, attribute, value FROM company_attributes")
#     rows = cur.fetchall()
#     conn.close()
#     return rows
