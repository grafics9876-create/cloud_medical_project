from models.user import User

class Pharmacist(User):
    def __init__(self, full_name, email, password, license_number):
        super().__init__(full_name, email, password, role="pharmacist")
        self.license_number = license_number