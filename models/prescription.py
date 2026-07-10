class Prescription:
    def __init__(self, patient, doctor, medicine_name, dosage, instructions):
        self.patient = patient
        self.doctor = doctor
        self.medicine_name = medicine_name
        self.dosage = dosage
        self.instructions = instructions