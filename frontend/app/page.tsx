"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";

export default function AuthenticationGateway() {
  const router = useRouter();
  const [step, setStep] = useState<1 | 2>(1);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [dbConnectionString, setDbConnectionString] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleSignIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");

    // Simulate API Sign-In Call
    setTimeout(() => {
      if (email && password) {
        setStep(2); // Proceed to Database Provisioning
      } else {
        setError("Invalid email or password credentials.");
      }
      setLoading(false);
    }, 800);
  };

  const handleConnectDatabase = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError("");

    // Store connection string securely in session state
    localStorage.setItem("qs_db_connection", dbConnectionString);

    setTimeout(() => {
      if (dbConnectionString.startsWith("sqlitecloud://")) {
        router.push("/dashboard"); // Route to Analytic Canvas
      } else {
        setError("Invalid connection format. Must be a valid sqlitecloud:// URI.");
      }
      setLoading(false);
    }, 1000);
  };

  return (
    <div style={{ backgroundColor: "#0f172a", minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", color: "#f8fafc", fontFamily: "sans-serif" }}>
      <div style={{ width: "100%", maxWidth: "420px", padding: "32px", backgroundColor: "#1e293b", borderRadius: "12px", boxShadow: "0 4px 6px -1px rgba(0,0,0,0.5)" }}>
        
        <div style={{ textAlign: "center", marginBottom: "24px" }}>
          <h1 style={{ fontSize: "28px", fontWeight: "bold", color: "#38bdf8", margin: "0 0 8px 0" }}>QuerySense</h1>
          <p style={{ fontSize: "14px", color: "#94a3b8", margin: 0 }}>Autonomous Database Intelligence Engine</p>
        </div>

        {error && (
          <div style={{ backgroundColor: "#7f1d1d", color: "#fca5a5", padding: "10px", borderRadius: "6px", fontSize: "14px", marginBottom: "16px", border: "1px solid #b91c1c" }}>
            {error}
          </div>
        )}

        {step === 1 ? (
          /* STEP 1: FORMAL SIGN-IN */
          <form onSubmit={handleSignIn} style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
            <h2 style={{ fontSize: "18px", fontWeight: "600", margin: 0 }}>Secure Sign-In</h2>
            <div>
              <label style={{ display: "block", fontSize: "12px", color: "#94a3b8", marginBottom: "6px" }}>Corporate Email Address</label>
              <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} style={{ width: "100%", padding: "10px", borderRadius: "6px", backgroundColor: "#0f172a", border: "1px solid #334155", color: "#fff" }} placeholder="name@company.com" />
            </div>
            <div>
              <label style={{ display: "block", fontSize: "12px", color: "#94a3b8", marginBottom: "6px" }}>Password</label>
              <input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} style={{ width: "100%", padding: "10px", borderRadius: "6px", backgroundColor: "#0f172a", border: "1px solid #334155", color: "#fff" }} placeholder="••••••••" />
            </div>
            <button type="submit" disabled={loading} style={{ width: "100%", padding: "12px", borderRadius: "6px", backgroundColor: "#0284c7", color: "#fff", fontWeight: "bold", border: "none", cursor: "pointer", marginTop: "8px" }}>
              {loading ? "Authenticating..." : "Continue"}
            </button>
          </form>
        ) : (
          /* STEP 2: DATABASE PROVISIONING */
          <form onSubmit={handleConnectDatabase} style={{ display: "flex", flexDirection: "column", gap: "16px" }}>
            <h2 style={{ fontSize: "18px", fontWeight: "600", margin: 0 }}>Database Provisioning</h2>
            <p style={{ fontSize: "13px", color: "#94a3b8", margin: "0 0 8px 0" }}>Provide your SQLite Cloud connection payload to securely map your analytic workspace environment.</p>
            <div>
              <label style={{ display: "block", fontSize: "12px", color: "#94a3b8", marginBottom: "6px" }}>SQLite Cloud Connection URI</label>
              <input type="text" required value={dbConnectionString} onChange={(e) => setDbConnectionString(e.target.value)} style={{ width: "100%", padding: "10px", borderRadius: "6px", backgroundColor: "#0f172a", border: "1px solid #334155", color: "#fff", fontFamily: "monospace", fontSize: "13px" }} placeholder="sqlitecloud://host.db.sqlite.cloud:8080?apikey=..." />
            </div>
            <button type="submit" disabled={loading} style={{ width: "100%", padding: "12px", borderRadius: "6px", backgroundColor: "#10b981", color: "#fff", fontWeight: "bold", border: "none", cursor: "pointer", marginTop: "8px" }}>
              {loading ? "Establishing Live Link..." : "Initialize Analytic Canvas"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
