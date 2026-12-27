
import axios from "axios";

interface ApiErrorDetail {
  field: string;
  message: string;
  type: string;
}

interface ApiErrorResponse {
  error: {
    code: string;
    message: string;
    details: ApiErrorDetail[] | null;
    request_id: string;
  };
}

export function getApiError(error: unknown) {
  if (axios.isAxiosError<ApiErrorResponse>(error)) {
    const apiError = error.response?.data?.error;

    if (apiError?.message) {
      return {
        code: apiError.code,
        message: apiError.message,
        details: apiError.details,
        requestId: apiError.request_id,
      };
    }

    if (error.code === "ECONNABORTED") {
      return {
        code: "REQUEST_TIMEOUT",
        message: "The request timed out. Please try again.",
      };
    }

    if (!error.response) {
      return {
        code: "NETWORK_ERROR",
        message: "Unable to connect to MailQueue.",
      };
    }
  }

  return {
    code: "UNKNOWN_ERROR",
    message: "Something went wrong. Please try again.",
  };
}
