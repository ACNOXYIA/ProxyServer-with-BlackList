import sqlite3
import os 

DB_NAME = "blacklist.db"

def _get_conn():
    return sqlite3.connect(DB_NAME)

def init_db():
    """creates the db file if it dosen't exist
    """
    try:
        with _get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXIST blacklist (
                         ip TEXT PRIMARY KEY
                    )
            """)
    except Exception as e:
        print(f"Database Error: {e}")

def add_ip(ip: str) -> bool:
    """Adds an ip address

    Args:
        ip (str): 

    Returns:
        bool: returns true if added false otherwise
    """
    try:
        with _get_conn() as conn:
            conn.execute("INSERT INTO blacklist (ip) VALUES (?)", (ip,))
            conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False 
    except Exception as e:
        print(f"DB Write Error: {e}")
        return False
    
def remove_ip(ip: str):
    """Removes an ip adress

    Args:
        ip (str): 
    """
    try:
        with _get_conn() as conn:
            conn.execute("DELETE FROM blacklist WHERE ip = ?", (ip,))
            conn.commit()
    except Exception as e:
        print(f"DB Delete Error: {e}")