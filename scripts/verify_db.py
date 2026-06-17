import sqlite3
DB = "C:/Users/User/Desktop/Claude/Poland_ERP/data/db/poland_erp.db"
c = sqlite3.connect(DB)
c.execute("PRAGMA foreign_keys=ON")
tables = c.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
print("Tables:", [t[0] for t in tables])
rows = c.execute("SELECT * FROM entity_master").fetchall()
print("entity_master:", rows)
c.close()
