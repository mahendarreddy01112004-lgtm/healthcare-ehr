from getpass import getpass
import pymysql
from werkzeug.security import generate_password_hash
from config import DB_PASSWORD

db = pymysql.connect(user="root", password=DB_PASSWORD, database="ehr",
                     unix_socket="/tmp/mysql.sock")
with db.cursor() as cur:
    for username, role in [("doctor", "doctor"), ("reception", "receptionist")]:
        password = getpass(f"New password for {username}: ")
        cur.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s) "
            "ON DUPLICATE KEY UPDATE password_hash = VALUES(password_hash)",
            (username, generate_password_hash(password), role))
db.commit()
db.close()
print("Users saved")