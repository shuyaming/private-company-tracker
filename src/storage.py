import sqlite3

DB_PATH = "facts.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS facts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric TEXT,
            value TEXT,
            numeric_value REAL,
            unit TEXT,
            as_of TEXT,
            reported_date TEXT,
            source TEXT,
            quote TEXT,
            confidence TEXT,
            corroborating TEXT,
            contradictions TEXT
        )
    ''')
    conn.commit()
    conn.close()

def deduplicate_and_store(facts):
    init_db()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    inserted = 0
    merged = 0
    for fact in facts:
        c.execute('SELECT id, source, corroborating, confidence FROM facts WHERE metric=? AND as_of=? AND numeric_value=?',
                  (fact['metric'], fact['as_of'], fact['numeric_value']))
        existing = c.fetchone()
        if existing:
            fact_id, old_source, old_corroborating, old_confidence = existing
            new_corroborating = old_corroborating + ", " + fact['source'] if old_corroborating else fact['source']
            conf_priority = {'high': 3, 'medium': 2, 'low': 1}
            new_conf = old_confidence if conf_priority.get(old_confidence, 0) >= conf_priority.get(fact['confidence'], 0) else fact['confidence']
            c.execute('UPDATE facts SET corroborating=?, source=?, confidence=? WHERE id=?',
                      (new_corroborating, old_source + ", " + fact['source'], new_conf, fact_id))
            merged += 1
        else:
            c.execute('''
                INSERT INTO facts 
                (metric, value, numeric_value, unit, as_of, reported_date, source, quote, confidence, corroborating, contradictions)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)
            ''', (fact['metric'], fact['value'], fact['numeric_value'], fact['unit'],
                  fact['as_of'], fact['reported_date'], fact['source'],
                  fact['quote'], fact['confidence'], "", ""))
            inserted += 1
    conn.commit()
    conn.close()
    print(f"✅ Storage complete: {inserted} new, {merged} merged")

def load_all_facts():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT * FROM facts')
    columns = [desc[0] for desc in c.description]
    rows = c.fetchall()
    conn.close()
    return [dict(zip(columns, row)) for row in rows]