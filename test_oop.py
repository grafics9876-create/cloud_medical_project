from models.patient import Patient
from models.doctor import Doctor
from models.prescription import Prescription

patient = Patient("David Cohen", "david@test.com", "1234", 35, "male", "0501234567")
doctor = Doctor("Dr. Levi", "doctor@test.com", "1234", "Cardiology")

prescription = Prescription(patient, doctor, "Aspirin", "100mg", "Once a day")

print(patient.full_name)
print(patient.email)
print(patient.role)
print(doctor.specialization)
print(prescription.medicine_name)