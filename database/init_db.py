from db import get_db_connection

conn = get_db_connection()

conn.execute("DROP TABLE IF EXISTS prescriptions")
conn.execute("DROP TABLE IF EXISTS visits")
conn.execute("DROP TABLE IF EXISTS patients")
conn.execute("DROP TABLE IF EXISTS users")

conn.execute("""
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT,
    email TEXT UNIQUE,
    password TEXT,
    role TEXT
)
""")

conn.execute("""
CREATE TABLE patients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_number TEXT UNIQUE,
    full_name TEXT,
    email TEXT,
    phone TEXT,
    birth_date TEXT,
    age INTEGER,
    gender TEXT,
    pregnant TEXT,
    nursing TEXT,
    photo TEXT
)
""")

conn.execute("""
CREATE TABLE visits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER,
    visit_date TEXT,
    doctor_name TEXT,
    diagnosis TEXT,
    FOREIGN KEY(patient_id) REFERENCES patients(id)
)
""")

conn.execute("""
CREATE TABLE prescriptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id INTEGER,
    medicine_name TEXT,
    dosage TEXT,
    instructions TEXT,
    status TEXT DEFAULT 'Open',
    FOREIGN KEY(patient_id) REFERENCES patients(id)
)
""")

conn.execute("""
INSERT INTO users (full_name, email, password, role)
VALUES
('System Admin', 'admin@medcore.com', '1234', 'admin'),
('Doctor User', 'doctor@medcore.com', '1234', 'doctor'),
('Pharmacist User', 'pharmacist@medcore.com', '1234', 'pharmacist')
""")

conn.commit()
conn.close()

print("Database created successfully")