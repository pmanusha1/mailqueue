import { createBrowserRouter } from "react-router-dom";
import HomePage from "@/pages/HomePage";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <HomePage />,
  },
  {
    path: "/register",
    lazy: async () => {
      const { default: RegisterPage } = await import(
        "@/features/auth/pages/register-page"
      );
  
      return {
        Component: RegisterPage,
      };
    },
  }
]);