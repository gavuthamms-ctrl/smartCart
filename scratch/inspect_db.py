import sqlite3

try:
    conn = sqlite3.connect('smart_cart.db')
    cursor = conn.cursor()
    
    # Get list of tables
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [t[0] for t in cursor.fetchall()]
    print("Tables in database:", tables)
    
    for table in tables:
        cursor.execute(f"PRAGMA table_info({table});")
        info = cursor.fetchall()
        cols = [c[1] for c in info]
        print(f"\nTable {table}: columns {cols}")
        
        # Get count
        cursor.execute(f"SELECT COUNT(*) FROM {table};")
        count = cursor.fetchone()[0]
        print(f"  Row count: {count}")
        
        # Print first row
        if count > 0:
            cursor.execute(f"SELECT * FROM {table} LIMIT 1;")
            row = cursor.fetchone()
            print(f"  First row: {row}")
            
    conn.close()
except Exception as e:
    print("ERROR:", e)
