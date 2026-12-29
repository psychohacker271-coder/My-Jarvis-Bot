"""NEXORA cloud-facing state core. No public deployment or provider implied."""
import sqlite3
from pathlib import Path

AGENTS = ("nexora", "kai", "ryan", "maya", "angel", "riya")

class State:
    def __init__(self, path):
        self.path = str(path)
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS selection (
                user_id TEXT NOT NULL, device_id TEXT NOT NULL,
                agent TEXT NOT NULL, PRIMARY KEY(user_id,device_id));
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id TEXT NOT NULL, agent TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user','assistant')),
                content TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS messages_lookup ON messages(user_id,agent,id);
            """)
    def connect(self):
        return sqlite3.connect(self.path, timeout=10)
    @staticmethod
    def agent(value):
        if value not in AGENTS:
            raise ValueError("Unknown assistant")
        return value
    @staticmethod
    def identity(value):
        if not isinstance(value, str) or not value.strip() or len(value)>128:
            raise ValueError("Invalid identity")
        return value
    def select(self, user, device, agent):
        user, device, agent = self.identity(user), self.identity(device), self.agent(agent)
        with self.connect() as db:
            db.execute("""INSERT INTO selection VALUES(?,?,?)
                       ON CONFLICT(user_id,device_id) DO UPDATE SET agent=excluded.agent""",
                       (user,device,agent))
        return agent
    def selected(self,user,device):
        user,device=self.identity(user),self.identity(device)
        with self.connect() as db:
            row=db.execute("SELECT agent FROM selection WHERE user_id=? AND device_id=?",
                           (user,device)).fetchone()
        return row[0] if row else "nexora"
    def append(self,user,agent,role,content):
        user,agent=self.identity(user),self.agent(agent)
        if role not in ("user","assistant") or not isinstance(content,str) or not content.strip() or len(content)>16000:
            raise ValueError("Invalid message")
        with self.connect() as db:
            return db.execute("INSERT INTO messages(user_id,agent,role,content) VALUES(?,?,?,?)",
                              (user,agent,role,content)).lastrowid
    def history(self,user,agent,limit=30):
        user,agent=self.identity(user),self.agent(agent)
        if type(limit) is not int or not 1<=limit<=100:
            raise ValueError("Invalid limit")
        with self.connect() as db:
            rows=db.execute("SELECT role,content FROM messages WHERE user_id=? AND agent=? ORDER BY id DESC LIMIT ?",
                            (user,agent,limit)).fetchall()
        return [{"role":r,"content":c} for r,c in reversed(rows)]
