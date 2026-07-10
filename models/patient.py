from models.user import User

class Patient(User):
    def __init__(self, full_name, email, password, age, gender, phone):
        super().__init__(full_name, email, password, role="patient")
        self.age = age
        self.gender = gender
        self.phone = phone