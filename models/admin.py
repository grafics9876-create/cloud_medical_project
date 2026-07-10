from models.user import User

class Admin(User):
    def __init__(self, full_name, email, password):
        super().__init__(full_name, email, password, role="admin")