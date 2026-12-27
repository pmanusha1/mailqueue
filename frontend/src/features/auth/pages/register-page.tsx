
import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import {
  AlertCircle,
  CheckCircle2,
  Eye,
  EyeOff,
  Loader2,
  Mail,
} from "lucide-react";

import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { getApiError } from "@/lib/api-error";

import { useRegister } from "../hooks/use-register";
import {
  registerSchema,
  type RegisterFormData,
} from "../schemas/register.schema";

export default function RegisterPage() {
  const [showPassword, setShowPassword] = useState(false);

  const registration = useRegister();

  const {
    register,
    handleSubmit,
    setError,
    reset,
    formState: { errors },
  } = useForm<RegisterFormData>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      name: "",
      email: "",
      password: "",
      confirmPassword: "",
    },
  });

  const onSubmit = (data: RegisterFormData) => {
    registration.mutate(
      {
        name: data.name,
        email: data.email,
        password: data.password,
      },
      {
        onSuccess: () => {
          reset();
        },
        onError: (error) => {
          const apiError = getApiError(error);

          if (apiError.code === "EMAIL_ALREADY_EXISTS") {
            setError("email", {
              type: "server",
              message: apiError.message,
            });
          }
        },
      }
    );
  };

  const apiError = registration.isError
    ? getApiError(registration.error)
    : null;

  return (
    <main className="dark min-h-screen bg-slate-950 px-4 py-12 text-slate-100">
      <div className="mx-auto flex max-w-md flex-col gap-8">
        <div className="flex items-center justify-center gap-3">
          <div className="rounded-xl bg-indigo-600 p-3">
            <Mail className="size-6 text-white" />
          </div>

          <span className="text-2xl font-semibold">
            MailQueue
          </span>
        </div>

        <Card className="border-slate-800 bg-slate-900 text-slate-100">
          <CardContent className="space-y-6 p-6 sm:p-8">
            <div className="space-y-2 text-center">
              <h1 className="text-2xl font-semibold">
                Create your account
              </h1>

              <p className="text-sm text-slate-400">
                Start building reliable notification workflows.
              </p>
            </div>

            {registration.isSuccess ? (
              <Alert className="border-emerald-800 bg-emerald-950 text-emerald-300">
                <CheckCircle2 className="size-4" />
                <AlertDescription>
                  Account created successfully! Welcome to
                  MailQueue.
                </AlertDescription>
              </Alert>
            ) : (
              <form
                onSubmit={handleSubmit(onSubmit)}
                className="space-y-5"
                noValidate
              >
                {apiError &&
                  apiError.code !== "EMAIL_ALREADY_EXISTS" && (
                    <Alert
                      variant="destructive"
                      className="border-red-900 bg-red-950"
                    >
                      <AlertCircle className="size-4" />

                      <AlertDescription>
                        {apiError.message}

                        {"requestId" in apiError &&
                          apiError.requestId && (
                            <span className="mt-2 block break-all text-xs">
                              Request ID: {apiError.requestId}
                            </span>
                          )}
                      </AlertDescription>
                    </Alert>
                  )}

                <fieldset
                  disabled={registration.isPending}
                  className="space-y-5"
                >
                  <div className="space-y-2">
                    <Label htmlFor="name">Full name</Label>

                    <Input
                      id="name"
                      placeholder="Enter your name"
                      autoComplete="name"
                      aria-invalid={!!errors.name}
                      {...register("name")}
                    />

                    {errors.name && (
                      <p className="text-sm text-red-400">
                        {errors.name.message}
                      </p>
                    )}
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="email">
                      Email address
                    </Label>

                    <Input
                      id="email"
                      type="email"
                      placeholder="you@example.com"
                      autoComplete="email"
                      aria-invalid={!!errors.email}
                      {...register("email")}
                    />

                    {errors.email && (
                      <p className="text-sm text-red-400">
                        {errors.email.message}
                      </p>
                    )}
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="password">
                      Password
                    </Label>

                    <div className="relative">
                      <Input
                        id="password"
                        type={showPassword ? "text" : "password"}
                        placeholder="Enter your password"
                        autoComplete="new-password"
                        className="pr-10"
                        aria-invalid={!!errors.password}
                        {...register("password")}
                      />

                      <button
                        type="button"
                        onClick={() =>
                          setShowPassword((previous) => !previous)
                        }
                        aria-label={
                          showPassword
                            ? "Hide password"
                            : "Show password"
                        }
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400"
                      >
                        {showPassword ? (
                          <EyeOff className="size-4" />
                        ) : (
                          <Eye className="size-4" />
                        )}
                      </button>
                    </div>

                    <p className="text-xs text-slate-400">
                      Use at least 15 characters.
                    </p>

                    {errors.password && (
                      <p className="text-sm text-red-400">
                        {errors.password.message}
                      </p>
                    )}
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="confirmPassword">
                      Confirm password
                    </Label>

                    <Input
                      id="confirmPassword"
                      type={showPassword ? "text" : "password"}
                      placeholder="Confirm your password"
                      autoComplete="new-password"
                      aria-invalid={!!errors.confirmPassword}
                      {...register("confirmPassword")}
                    />

                    {errors.confirmPassword && (
                      <p className="text-sm text-red-400">
                        {errors.confirmPassword.message}
                      </p>
                    )}
                  </div>

                  <Button
                    type="submit"
                    disabled={registration.isPending}
                    className="w-full bg-indigo-600 text-white hover:bg-indigo-500"
                  >
                    {registration.isPending ? (
                      <>
                        <Loader2 className="mr-2 size-4 animate-spin" />
                        Creating account...
                      </>
                    ) : (
                      "Create account"
                    )}
                  </Button>
                </fieldset>
              </form>
            )}
          </CardContent>
        </Card>

        <p className="text-center text-xs text-slate-500">
          MailQueue · Asynchronous notification infrastructure
        </p>
      </div>
    </main>
  );
}
