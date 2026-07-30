from db import get_db_connection

conn = get_db_connection()

conn.execute("DROP TABLE IF EXISTS prescriptions")
conn.execute("DROP TABLE IF EXISTS visits")
conn.execute("DROP TABLE IF EXISTS patients")
conn.execute("DROP TABLE IF EXISTS users")

conn.execute("""
CREATE TABLE users (
    id INT IDENTITY(1,1) PRIMARY KEY,
    full_name NVARCHAR(200),
    email NVARCHAR(200) UNIQUE,
    password NVARCHAR(200),
    role NVARCHAR(50)
)
""")

conn.execute("""
CREATE TABLE patients (
    id INT IDENTITY(1,1) PRIMARY KEY,
    id_number NVARCHAR(50) UNIQUE,
    full_name NVARCHAR(200),
    email NVARCHAR(200),
    phone NVARCHAR(50),
    birth_date NVARCHAR(20),
    age INT,
    gender NVARCHAR(20),
    pregnant NVARCHAR(10),
    nursing NVARCHAR(10),
    photo NVARCHAR(500)
)
""")

conn.execute("""
CREATE TABLE visits (
    id INT IDENTITY(1,1) PRIMARY KEY,
    patient_id INT,
    visit_date NVARCHAR(20),
    doctor_name NVARCHAR(200),
    diagnosis NVARCHAR(MAX),
    FOREIGN KEY (patient_id) REFERENCES patients(id)
)
""")

conn.execute("""
CREATE TABLE prescriptions (
    id INT IDENTITY(1,1) PRIMARY KEY,
    patient_id INT,
    medicine_name NVARCHAR(200),
    dosage NVARCHAR(200),
    instructions NVARCHAR(MAX),
    status NVARCHAR(50) DEFAULT 'Open',
    FOREIGN KEY (patient_id) REFERENCES patients(id)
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

print("Cloud database created successfully")