import sqlite3
import json

def dump_sqlite_to_mysql():
    sqlite_db = "smart_cart.db"
    mysql_sql = "mysql_migration.sql"
    
    conn = sqlite3.connect(sqlite_db)
    cursor = conn.cursor()
    
    # Get table list in order of dependency to avoid foreign key errors
    tables_order = [
        "users", "categories", "sellers", "addresses", "coupons", "suppliers", 
        "products", "product_variants", "reviews", "homepage_slides", "sessions", 
        "refresh_tokens", "carts", "cart_items", "orders", "order_items", 
        "shipments", "invoices", "coupon_redemptions", "offers", "flash_sales", 
        "wishlist_items", "product_views", "search_queries", "product_questions", 
        "product_answers", "support_tickets", "support_ticket_messages", 
        "fraud_flags", "review_flags", "shipment_status_events", 
        "answer_upvotes", "return_requests", "wallet_credits", "subscribers"
    ]
    
    # Check what tables actually exist
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    existing_tables = [t[0] for t in cursor.fetchall()]
    
    tables_order = [t for t in tables_order if t in existing_tables]
    
    with open(mysql_sql, "w", encoding="utf-8") as f:
        f.write("-- Smart Cart MySQL Migration Dump\n")
        f.write("SET FOREIGN_KEY_CHECKS = 0;\n\n")
        
        for table in tables_order:
            f.write(f"-- Dumping data for table `{table}`\n")
            
            # Fetch column names
            cursor.execute(f"PRAGMA table_info({table});")
            columns_info = cursor.fetchall()
            cols = [f"`{c[1]}`" for c in columns_info]
            cols_str = ", ".join(cols)
            
            cursor.execute(f"SELECT * FROM {table};")
            rows = cursor.fetchall()
            
            if not rows:
                f.write(f"-- No rows in `{table}`\n\n")
                continue
                
            for row in rows:
                vals = []
                for val in row:
                    if val is None:
                        vals.append("NULL")
                    elif isinstance(val, (int, float)):
                        vals.append(str(val))
                    else:
                        # Escape strings
                        escaped = str(val).replace("\\", "\\\\").replace("'", "\\'")
                        vals.append(f"'{escaped}'")
                vals_str = ", ".join(vals)
                f.write(f"INSERT INTO `{table}` ({cols_str}) VALUES ({vals_str});\n")
            f.write("\n")
            
        f.write("SET FOREIGN_KEY_CHECKS = 1;\n")
        
    print(f"Successfully generated {mysql_sql}")
    conn.close()

if __name__ == "__main__":
    dump_sqlite_to_mysql()
