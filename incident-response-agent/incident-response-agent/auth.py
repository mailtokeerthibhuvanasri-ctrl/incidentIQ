import hashlib, hmac, os, secrets

from db import run

run("CREATE TABLE IF NOT EXISTS users(name TEXT PRIMARY KEY, salt BLOB, hash BLOB)")
run("CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, name TEXT)")
run("CREATE TABLE IF NOT EXISTS chats(id INTEGER PRIMARY KEY, name TEXT, question TEXT, "
    "answer TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP)")


def digest(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)


def start(name):
    token = secrets.token_urlsafe(32)
    run("INSERT INTO sessions VALUES(?,?)", (token, name))
    return token


def register(name, password):
    if run("SELECT 1 FROM users WHERE name=?", (name,)):
        return None
    salt = os.urandom(16)
    run("INSERT INTO users VALUES(?,?,?)", (name, salt, digest(password, salt)))
    return start(name)


def login(name, password):
    row = run("SELECT * FROM users WHERE name=?", (name,))
    if row and hmac.compare_digest(row[0]["hash"], digest(password, row[0]["salt"])):
        return start(name)


def who(token):
    row = run("SELECT name FROM sessions WHERE token=?", (token or "",))
    return row[0]["name"] if row else None
