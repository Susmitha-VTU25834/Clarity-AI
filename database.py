import sqlite3

conn = sqlite3.connect("database.db")
cursor = conn.cursor()

# Remove old results table
cursor.execute("DROP TABLE IF EXISTS results")

# Create correct results table
cursor.execute("""
CREATE TABLE results(
id INTEGER PRIMARY KEY AUTOINCREMENT,
username TEXT,
score INTEGER,
level TEXT
)
""")

conn.commit()
conn.close()

print("Results table fixed successfully!")