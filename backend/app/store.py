import json, sqlite3, threading
from contextlib import contextmanager
from datetime import datetime, timezone
from .config import DB

def now(): return datetime.now(timezone.utc).isoformat(timespec="milliseconds")

class Store:
    def __init__(self, path=DB, retain=None):
        self.path = path
        self.retain = retain
        self.lock = threading.RLock()
        with self.connect() as db:
            db.executescript("""CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, created TEXT NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS episodes(id TEXT PRIMARY KEY, created TEXT NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS benchmarks(id TEXT PRIMARY KEY, created TEXT NOT NULL, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS comparisons(id TEXT PRIMARY KEY, created TEXT NOT NULL, payload TEXT NOT NULL);""")
    @contextmanager
    def connect(self):
        """Commit or roll back each transaction, then release the OS file handle.
        sqlite3.Connection.__exit__ does not close a connection. Explicit close
        is necessary for Windows to remove temporary database files.
        """
        db = sqlite3.connect(self.path, timeout=15)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()
    def save(self, table, item):
        if table not in ("runs","episodes","benchmarks","comparisons"): raise ValueError("table")
        with self.lock, self.connect() as db:
            db.execute(f"INSERT OR REPLACE INTO {table} VALUES (?,?,?)",(item["id"],item.get("created",now()),json.dumps(item,ensure_ascii=False)))
            if self.retain:
                db.execute(f"DELETE FROM {table} WHERE id NOT IN (SELECT id FROM {table} ORDER BY created DESC LIMIT ?)",(self.retain,))
    def get(self, table, id):
        if table not in ("runs","episodes","benchmarks","comparisons"): raise ValueError("table")
        with self.connect() as db:
            row=db.execute(f"SELECT payload FROM {table} WHERE id=?",(id,)).fetchone()
        return json.loads(row["payload"]) if row else None
    def list(self, table, limit=100):
        if table not in ("runs","episodes","benchmarks","comparisons"): raise ValueError("table")
        with self.connect() as db:
            rows=db.execute(f"SELECT payload FROM {table} ORDER BY created DESC LIMIT ?",(limit,)).fetchall()
        return [json.loads(row["payload"]) for row in rows]
    def relevant(self, case, limit=3):
        rows=self.list("episodes",100)
        def similarity(row):
            return 4*(row["case_id"]==case["id"])+2*(row["category"]==case["category"])+len(set(row["departments"]) & {r["department"] for r in case["records"]})
        return [row for row in sorted(rows,key=similarity,reverse=True) if similarity(row)>0][:limit]
