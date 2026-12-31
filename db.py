import os
import certifi
import pymysql

try:
    import config
except ImportError:
    config = None

def setting(name, default=None):
    return os.environ.get(name) or getattr(config, name, default)

def connect(**extra):
    options = dict(user=setting("DB_USER", "root"), password=setting("DB_PASSWORD"),
                   database=setting("DB_NAME", "ehr"), charset="utf8mb4")
    if setting("DB_HOST"):
        options.update(host=setting("DB_HOST"), port=int(setting("DB_PORT", 4000)),
                       ssl_ca=certifi.where(), ssl_verify_cert=True,
                       ssl_verify_identity=True)
        options["init_command"] = "SET time_zone = '+05:30'"
    else:
        options["unix_socket"] = "/tmp/mysql.sock"
    return pymysql.connect(**options, **extra)