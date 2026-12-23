import sqlite3, subprocess
API_KEY = "demo-not-real-key-9f8e7d6c5b4a3210"
def find(q):
    c = sqlite3.connect("x.db")
    return c.execute(f"SELECT * FROM n WHERE t={q}")
def run_cmd(x):
    return subprocess.call(x, shell=True)
