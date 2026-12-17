import sqlite3
from contextlib import closing

PATH = "recall.db"


def run(sql, args=()):
    with closing(sqlite3.connect(PATH)) as con, con:
        con.row_factory = sqlite3.Row
        con.execute("CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, kind TEXT, "
                    "alert TEXT, fix TEXT, worked INTEGER, at TEXT DEFAULT CURRENT_TIMESTAMP)")
        return [dict(r) for r in con.execute(sql, args)]


def log(kind, alert, fix=None, worked=None):
    run("INSERT INTO events(kind,alert,fix,worked) VALUES(?,?,?,?)", (kind, alert, fix, worked))


def dashboard():
    return {
        "stats": run("SELECT COALESCE(SUM(kind='alert'),0) alerts, COALESCE(SUM(worked=1),0) worked, "
                     "COALESCE(SUM(worked=0),0) failed, COALESCE(SUM(kind='postmortem'),0) lessons FROM events")[0],
        "fixes": run("SELECT fix, SUM(worked) wins, COUNT(*) tries FROM events WHERE kind='outcome' "
                     "GROUP BY lower(fix) ORDER BY 1.0*SUM(worked)/COUNT(*) DESC, tries DESC LIMIT 8"),
        "recent": run("SELECT kind, alert, at FROM events ORDER BY id DESC LIMIT 8"),
    }
