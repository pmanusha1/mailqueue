from fastapi import APIRouter, Depends, Response, status

from app.modules.auth.cookies import set_refresh_cookie
from app.modules.auth.dependencies import (
    AuthServiceDep,
    CurrentUserDep,
    validate_trusted_origin,
)
from app.modules.auth.schemas import (
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    responses={
        409: {"description": "Email already registered"},
        422: {"description": "Invalid registration data"},
        503: {"description": "Database unavailable"},
    },
)
async def register_user(
    data: UserRegister,
    auth_service: AuthServiceDep,
) -> UserResponse:
    """
    Register a new user with the provided registration data.

    - **data**: User registration data (name, email, password)
    - **auth_service**: Dependency injection of the authentication service

    Returns the registered user information.
    """
    user = await auth_service.register(data)

    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(validate_trusted_origin)],
    summary="Authenticate user and create session",
    responses={
        401: {"description": "Invalid credentials"},
        403: {"description": "Untrusted request origin"},
        422: {"description": "Invalid login data"},
        503: {"description": "Database unavailable"},
    },
)
async def login(
    data: UserLogin,
    response: Response,
    auth_service: AuthServiceDep,
) -> TokenResponse:
    """
    Authenticate a user with the provided login credentials.

    - **data**: User login credentials (email, password)
    - **response**: FastAPI Response object to set cookies
    - **auth_service**: Dependency injection of the authentication service

    Returns access and refresh tokens upon successful authentication.
    """
    result = await auth_service.login(data)

    set_refresh_cookie(
        response,
        refresh_token=result.refresh_token,
        expires_at=result.refresh_expires_at,
    )

    # 3. Prevent caching of sensitive authentication response
    response.headers["Cache-Control"] = "no-store"

    return TokenResponse(
        access_token=result.access_token,
        expires_in=result.expires_in,
    )


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get authenticated user profile",
    responses={
        401: {"description": "Unauthorized"},
        503: {"description": "Database unavailable"},
    },
)
async def get_me(
    current_user: CurrentUserDep,
    response: Response,
) -> UserResponse:
    """
    Retrieve the currently authenticated user's profile.
    """

    # 1. Prevent caching of user profile
    response.headers["Cache-Control"] = "no-store"

    # 2. Convert ORM object into response schema
    return UserResponse.model_validate(current_user)
