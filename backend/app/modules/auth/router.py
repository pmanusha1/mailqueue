from fastapi import APIRouter, status

from app.modules.auth.dependencies import AuthServiceDep
from app.modules.auth.schemas import UserRegister, UserResponse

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
