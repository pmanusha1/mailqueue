class AppError(Exception):
    code = "APPLICATION_ERROR"

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(self.message)


class EmailAlreadyExistsError(AppError):
    code = "EMAIL_ALREADY_EXISTS"

    def __init__(self) -> None:
        super().__init__("An account with this email already exists.")
