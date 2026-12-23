import { useQuery } from "@tanstack/react-query";
import { Mail, Server, RefreshCw } from "lucide-react";

import { apiClient } from "@/lib/axios";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

interface HealthResponse {
  status: string;
  service: string;
  version: string;
}

export default function HomePage() {
  const {
    data,
    isPending,
    isError,
    isFetching,
    refetch,
  } = useQuery({
    queryKey: ["health"],
    queryFn: async () => {
      const response =
        await apiClient.get<HealthResponse>("/health");

      return response.data;
    },
  });

  return (
    <main className="min-h-screen bg-slate-950 text-white
                     flex items-center justify-center p-6">

      <div className="w-full max-w-lg space-y-8">

        <div className="text-center space-y-4">
          <div className="mx-auto flex h-16 w-16
                          items-center justify-center
                          rounded-2xl bg-indigo-600">
            <Mail size={32} />
          </div>

          <h1 className="text-4xl font-bold">
            MailQueue
          </h1>

          <p className="text-slate-400">
            Reliable notification infrastructure
            for developers.
          </p>
        </div>

        <Card className="bg-slate-900 border-slate-800
                         text-white">

          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Server size={20} />
              Backend Status
            </CardTitle>
          </CardHeader>

          <CardContent className="space-y-4">

            <div className="flex justify-between">
              <span className="text-slate-400">
                Connection
              </span>

              <Badge
                variant={isError ? "destructive" : "secondary"}
                className={
                  data?.status === "healthy"
                    ? "bg-emerald-500/20 text-emerald-400"
                    : ""
                }
              >
                {isPending
                  ? "Connecting..."
                  : isError
                    ? "Disconnected"
                    : data?.status === "healthy"
                      ? "Connected"
                      : "Degraded"}
              </Badge>
            </div>

            {data && (
              <>
                <div className="flex justify-between">
                  <span className="text-slate-400">
                    Service
                  </span>
                  <span>{data.service}</span>
                </div>

                <div className="flex justify-between">
                  <span className="text-slate-400">
                    API Version
                  </span>
                  <span>{data.version}</span>
                </div>
              </>
            )}

            {isError && (
              <p className="text-sm text-red-400">
                Unable to connect to FastAPI.
                Make sure the backend is running.
              </p>
            )}

            <Button
              className="w-full bg-indigo-600
                         hover:bg-indigo-700 text-white"
              onClick={() => refetch()}
              disabled={isFetching}
            >
              <RefreshCw
                size={16}
                className={
                  isFetching ? "animate-spin" : ""
                }
              />
              Check Connection
            </Button>

          </CardContent>
        </Card>

        <p className="text-center text-sm text-slate-500">
          React · TypeScript · FastAPI · Python
        </p>

      </div>
    </main>
  );
}