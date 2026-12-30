import { useEffect, useState } from "react";
import { Activity, CheckCircle2, AlertCircle, LoaderCircle } from "lucide-react";
import { api } from "../services/api";

export default function BackendStatus() {
  const [status, setStatus] = useState("checking");
  const [message, setMessage] = useState("Connecting to backend...");

  useEffect(() => {
    let active = true;

    async function checkBackend() {
      try {
        const response = await api.get("/health");

        if (active) {
          setStatus("connected");
          setMessage(response.application || "Knowvia AI Backend");
        }
      } catch {
        if (active) {
          setStatus("error");
          setMessage("Backend connection failed");
        }
      }
    }

    checkBackend();

    return () => {
      active = false;
    };
  }, []);

  const styles = {
    checking: "bg-amber-50 text-amber-700",
    connected: "bg-emerald-50 text-emerald-700",
    error: "bg-red-50 text-red-700",
  };

  return (
    <div className={`flex items-center gap-3 rounded-xl p-4 ${styles[status]}`}>
      {status === "checking" && <LoaderCircle size={22} className="animate-spin" />}
      {status === "connected" && <CheckCircle2 size={22} />}
      {status === "error" && <AlertCircle size={22} />}

      <div>
        <p className="text-sm font-bold">
          {status === "connected"
            ? "Backend Connected"
            : status === "error"
              ? "Connection Error"
              : "Connecting..."}
        </p>

        <p className="mt-1 text-xs">{message}</p>
      </div>

      <Activity size={18} className="ml-auto" />
    </div>
  );
}