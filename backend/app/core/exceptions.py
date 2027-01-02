class AppError(Exception):
    code = "APPLICATION_ERROR"

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


# ============================================================
# Registration exceptions
# ============================================================


class EmailAlreadyExistsError(AppError):
    code = "EMAIL_ALREADY_EXISTS"

    def __init__(self):
        super().__init__("An account with this email already exists.")


# ============================================================
# Base authentication exception
# ============================================================


class AuthenticationError(AppError):
    code = "AUTHENTICATION_ERROR"


# ============================================================
# Login exceptions
# ============================================================


class InvalidCredentialsError(AuthenticationError):
    code = "INVALID_CREDENTIALS"

    def __init__(self):
        super().__init__("Invalid email or password.")


# ============================================================
# Access token exceptions
# ============================================================


class AccessTokenExpiredError(AuthenticationError):
    code = "ACCESS_TOKEN_EXPIRED"

    def __init__(self):
        super().__init__("Access token has expired.")


class InvalidAccessTokenError(AuthenticationError):
    code = "INVALID_ACCESS_TOKEN"

    def __init__(self):
        super().__init__("Invalid access token.")


# ============================================================
# Refresh token and session exceptions
# ============================================================


class InvalidRefreshTokenError(AuthenticationError):
    code = "INVALID_REFRESH_TOKEN"

    def __init__(self):
        super().__init__("Invalid refresh token.")


class SessionExpiredError(AuthenticationError):
    code = "SESSION_EXPIRED"

    def __init__(self):
        super().__init__("Session has expired. Please log in again.")


class SessionRevokedError(AuthenticationError):
    code = "SESSION_REVOKED"

    def __init__(self):
        super().__init__("Session has been revoked. Please log in again.")


class RefreshTokenReuseError(AuthenticationError):
    code = "REFRESH_TOKEN_REUSE"

    def __init__(self):
        super().__init__("Session is no longer valid. Please log in again.")


# ============================================================
# Request security exceptions
# ============================================================


class UntrustedOriginError(AppError):
    code = "UNTRUSTED_ORIGIN"

    def __init__(self):
        super().__init__("Request origin is not allowed.")
