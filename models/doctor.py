from models.user import User

class Doctor(User):
    def __init__(self, full_name, email, password, specialization):
        super().__init__(full_name, email, password, role="doctor")
        self.specialization = specialization