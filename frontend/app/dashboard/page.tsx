"use client";
import { useState, useEffect } from "react";

export default function AnalyticCanvas() {
  const [messages, setMessages] = useState<{ sender: "user" | "engine"; text: string }[]>([
    { sender: "engine", text: "QuerySense Engine initialized. Connected to live target. How can I assist with your data schema context today?" }
  ]);
  const [input, setInput] = useState("");
  const [dbUri, setDbUri] = useState("");

  useEffect(() => {
    setDbUri(localStorage.getItem("qs_db_connection") || "No database mounted");
  }, []);

  const handleSendMessage = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userMessage = input;
    setMessages((prev) => [...prev, { sender: "user", text: userMessage }]);
    setInput("");

    // Simulate Conversational NLU Track Parsing
    setTimeout(() => {
      setMessages((prev) => [
        ...prev,
        { sender: "engine", text: `Understood. Analyzing schema boundaries for prompt: "${userMessage}". Outputting validated relational mapping metrics...` }
      ]);
    }, 600);
  };

  return (
    <div style={{ display: "flex", height: "100vh", backgroundColor: "#0f172a", color: "#f8fafc", fontFamily: "sans-serif" }}>
      
      {/* SIDEBAR NAVIGATION */}
      <div style={{ width: "260px", backgroundColor: "#1e293b", borderRight: "1px solid #334155", display: "flex", flexDirection: "column", padding: "16px" }}>
        <div style={{ paddingBottom: "16px", borderBottom: "1px solid #334155", marginBottom: "16px" }}>
          <h3 style={{ margin: 0, color: "#38bdf8", fontSize: "18px", fontWeight: "bold" }}>QuerySense</h3>
          <span style={{ fontSize: "11px", color: "#94a3b8" }}>Enterprise Context Engine</span>
        </div>
        
        <div style={{ flexGrow: 1 }}>
          <div style={{ fontSize: "12px", textTransform: "uppercase", color: "#64748b", fontWeight: "bold", marginBottom: "8px" }}>Active Environment</div>
          <div style={{ fontSize: "11px", backgroundColor: "#0f172a", padding: "8px", borderRadius: "4px", wordBreak: "break-all", fontFamily: "monospace", color: "#34d399", marginBottom: "20px" }}>
            {dbUri.split("?")[0]} {/* Hide API key visually */}
          </div>

          <div style={{ fontSize: "12px", textTransform: "uppercase", color: "#64748b", fontWeight: "bold", marginBottom: "8px" }}>Session Query History</div>
          <div style={{ display: "flex", flexDirection: "column", gap: "8px", fontSize: "13px", color: "#cbd5e1" }}>
            <div style={{ padding: "6px", borderRadius: "4px", backgroundColor: "#334155", cursor: "pointer" }}>📊 Schema Introspection</div>
            <div style={{ padding: "6px", borderRadius: "4px", cursor: "pointer" }}>🔍 Core Data Inventory</div>
          </div>
        </div>

        <div style={{ paddingTop: "16px", borderTop: "1px solid #334155", fontSize: "12px", color: "#94a3b8", textAlign: "center" }}>
          Authenticated Secure Session
        </div>
      </div>

      {/* MAIN CHAT INTERACTIVE VIEW */}
      <div style={{ flexGrow: 1, display: "flex", flexDirection: "column", height: "100vh" }}>
        {/* Top Header */}
        <div style={{ padding: "16px 24px", borderBottom: "1px solid #334155", display: "flex", justifyContent: "between", alignItems: "center" }}>
          <h2 style={{ margin: 0, fontSize: "16px", fontWeight: "600" }}>Analytic Canvas Workspace</h2>
        </div>

        {/* Message Feed Container */}
        <div style={{ flexGrow: 1, padding: "24px", overflowY: "auto", display: "flex", flexDirection: "column", gap: "16px" }}>
          {messages.map((msg, idx) => (
            <div key={idx} style={{
              maxWidth: "70%",
              padding: "12px 16px",
              borderRadius: "8px",
              fontSize: "14px",
              lineHeight: "1.5",
              alignSelf: msg.sender === "user" ? "flex-end" : "flex-start",
              backgroundColor: msg.sender === "user" ? "#0284c7" : "#1e293b",
              color: "#fff"
            }}>
              <strong>{msg.sender === "user" ? "You: " : "QuerySense Engine: "}</strong>
              <div>{msg.text}</div>
            </div>
          ))}
        </div>

        {/* Interactive Query Input Bar */}
        <div style={{ padding: "24px", borderTop: "1px solid #334155", backgroundColor: "#0f172a" }}>
          <form onSubmit={handleSendMessage} style={{ display: "flex", gap: "12px" }}>
            <input 
              type="text" 
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask QuerySense to map or parse data using natural language..." 
              style={{ flexGrow: 1, padding: "14px", borderRadius: "8px", backgroundColor: "#1e293b", border: "1px solid #334155", color: "#fff", fontSize: "14px" }}
            />
            <button type="submit" style={{ padding: "0 24px", borderRadius: "8px", backgroundColor: "#0284c7", color: "#fff", fontWeight: "bold", border: "none", cursor: "pointer" }}>
              Analyze
            </button>
          </form>
        </div>
      </div>

    </div>
  );
}
