
import { apiClient } from "@/lib/axios";

import type {
  RegisterRequest,
  UserResponse,
} from "../types/auth.types";

export async function registerUser(
  data: RegisterRequest
): Promise<UserResponse> {
  const response = await apiClient.post<UserResponse>(
    "/auth/register",
    data
  );

  return response.data;
}
