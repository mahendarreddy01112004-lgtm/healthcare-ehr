from db import connect
import csv
from getpass import getpass
import pymysql

db = connect()

# Each pair is "table column": "CSV column"
TABLES = {
    "providers": {"id": "Id", "name": "NAME", "gender": "GENDER",
                  "speciality": "SPECIALITY"},
    "patients": {"id": "Id", "birthdate": "BIRTHDATE", "deathdate": "DEATHDATE",
                 "prefix": "PREFIX", "first_name": "FIRST", "last_name": "LAST",
                 "gender": "GENDER", "marital": "MARITAL", "address": "ADDRESS",
                 "city": "CITY", "state": "STATE", "zip": "ZIP"},
    "encounters": {"id": "Id", "patient_id": "PATIENT", "provider_id": "PROVIDER",
                   "start_time": "START", "stop_time": "STOP",
                   "encounter_class": "ENCOUNTERCLASS",
                   "description": "DESCRIPTION", "reason": "REASONDESCRIPTION"},
    "conditions": {"patient_id": "PATIENT", "encounter_id": "ENCOUNTER",
                   "start_date": "START", "stop_date": "STOP",
                   "description": "DESCRIPTION"},
    "medications": {"patient_id": "PATIENT", "encounter_id": "ENCOUNTER",
                    "start_date": "START", "stop_date": "STOP",
                    "description": "DESCRIPTION", "reason": "REASONDESCRIPTION"},
    "allergies": {"patient_id": "PATIENT", "encounter_id": "ENCOUNTER",
                  "start_date": "START", "stop_date": "STOP",
                  "description": "DESCRIPTION", "category": "CATEGORY",
                  "reaction": "DESCRIPTION1", "severity": "SEVERITY1"},
}

def clean(column, value):
    if value == "":
        return None
    if column in ("START", "STOP"):
        return value.replace("T", " ").replace("Z", "")
    return value

with db.cursor() as cur:
    for table, columns in TABLES.items():
        with open(f"data/{table}.csv", newline="", encoding="utf-8") as f:
            rows = [[clean(c, row[c]) for c in columns.values()]
                    for row in csv.DictReader(f)]
        names = ", ".join(columns)
        marks = ", ".join(["%s"] * len(columns))
        for i in range(0, len(rows), 5000):
            cur.executemany(f"INSERT INTO {table} ({names}) VALUES ({marks})",
                            rows[i:i + 5000])
            db.commit()
            print(f"{table}: {min(i + 5000, len(rows))} of {len(rows)}")
        cur.execute(f"SELECT COUNT(*) FROM {table}")
        print(f"{table}: CSV {len(rows)}, database {cur.fetchone()[0]}")

db.commit()
db.close()
print("Done")