"use client";

import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Bell, ChartBar, Database, FileText, Home, Layers, Moon, Search, Settings, SunMedium } from "lucide-react";
import { Panel, PanelGroup, ResizeHandle } from "react-resizable-panels";

const navItems = [
  { label: "Dashboard", icon: Home },
  { label: "Queries", icon: Search },
  { label: "Database", icon: Database },
  { label: "Insights", icon: ChartBar },
  { label: "Reports", icon: FileText },
  { label: "History", icon: Layers },
  { label: "Settings", icon: Settings },
];

const conversation = [
  {
    role: "user",
    headline: "Compare revenue and margin trends for the past 4 quarters.",
    body: "Use the consolidated sales and finance tables while keeping cancellation filters active.",
    timestamp: "09:12",
  },
  {
    role: "assistant",
    headline: "Revenue analysis ready.",
    body: "QuerySense is streaming an audit-safe SQL response that reconciles product, order, and margin signals.",
    timestamp: "09:12",
  },
];

const followUps = [
  "What changed in customer retention?",
  "Show the highest-risk accounts",
  "Surface inventory pressure points",
  "Explain margin variance by region",
];

const intentTags = ["Revenue Trend", "Margin Analysis", "Audit-safe"];
const entityTags = ["orders", "customers", "products", "transactions", "region"];

const healthMetrics = [
  { label: "DB latency", value: "38 ms", detail: "+8%" },
  { label: "Cache hit rate", value: "92%", detail: "stable" },
  { label: "Connection", value: "Secure", detail: "active" },
  { label: "Query load", value: "3.4 qps", detail: "+0.8" },
];

const trendData = [
  { quarter: "Q1", value: 78 },
  { quarter: "Q2", value: 94 },
  { quarter: "Q3", value: 108 },
  { quarter: "Q4", value: 102 },
];

const commandOptions = [
  "Open query palette",
  "Jump to insights",
  "View execution timeline",
  "Start a fresh session",
];

export default function DashboardPage() {
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [commandOpen, setCommandOpen] = useState(false);
  const [sql, setSql] = useState(
    "SELECT department, SUM(revenue) AS total_revenue, AVG(margin) AS avg_margin FROM sales WHERE event_date >= DATE('now','-12 months') GROUP BY department ORDER BY total_revenue DESC;"
  );
  const [selectedNav, setSelectedNav] = useState("Dashboard");

  useEffect(() => {
    const handleKeydown = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setCommandOpen((current) => !current);
      }
    };

    window.addEventListener("keydown", handleKeydown);
    document.documentElement.classList.toggle("light", theme === "light");
    return () => window.removeEventListener("keydown", handleKeydown);
  }, [theme]);

  return (
    <div className={`min-h-screen ${theme === "dark" ? "bg-slate-950 text-slate-100" : "bg-slate-50 text-slate-950"}`}>
      <header className="sticky top-0 z-50 border-b border-white/10 bg-slate-950/80 backdrop-blur-xl dark:bg-slate-950/90">
        <div className="mx-auto flex max-w-[1780px] flex-wrap items-center justify-between gap-3 px-5 py-4">
          <div className="flex items-center gap-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-3xl bg-gradient-to-br from-cyan-400 to-violet-500 text-slate-950 shadow-[0_24px_80px_-48px_rgba(56,189,248,0.8)]">QS</div>
            <div>
              <p className="text-xs uppercase tracking-[0.35em] text-cyan-300">QuerySense</p>
              <h1 className="text-base font-semibold sm:text-lg">AI database intelligence</h1>
            </div>
          </div>

          <div className="hidden items-center gap-3 rounded-full border border-white/10 bg-slate-900/60 px-4 py-3 shadow-lg shadow-black/10 sm:flex">
            <span className="text-xs uppercase tracking-[0.35em] text-slate-400">Database</span>
            <select className="min-w-[220px] bg-transparent text-sm text-white outline-none dark:text-slate-100">
              <option>production.sales_db</option>
              <option>analytics.reporting</option>
            </select>
          </div>

          <div className="flex items-center gap-3">
            <button onClick={() => setCommandOpen(true)} className="rounded-full bg-slate-800/80 px-4 py-2 text-sm text-white transition hover:bg-slate-700/90">Ctrl+K</button>
            <button className="rounded-full bg-slate-800/80 p-3 text-slate-200 transition hover:bg-slate-700/90">
              <Bell className="h-5 w-5" />
            </button>
            <button onClick={() => setTheme(theme === "dark" ? "light" : "dark")} className="rounded-full bg-slate-800/80 p-3 text-slate-200 transition hover:bg-slate-700/90">
              {theme === "dark" ? <SunMedium className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
            </button>
            <div className="flex h-11 w-11 items-center justify-center rounded-full bg-gradient-to-br from-slate-700/90 to-slate-900 text-white shadow-[0_20px_40px_-24px_rgba(15,23,42,0.9)]">J</div>
          </div>
        </div>
      </header>

      <div className="mx-auto grid max-w-[1780px] grid-cols-[78px_minmax(0,1fr)] gap-6 px-5 py-6 xl:grid-cols-[78px_minmax(0,1fr)_360px]">
        <aside className="flex flex-col items-center gap-4 rounded-[2rem] bg-slate-950/75 p-3 shadow-[0_40px_100px_-70px_rgba(15,23,42,0.8)] backdrop-blur-xl">
          {navItems.map((item) => {
            const Icon = item.icon;
            const active = item.label === selectedNav;
            return (
              <button
                key={item.label}
                onClick={() => setSelectedNav(item.label)}
                className={`flex h-14 w-14 items-center justify-center rounded-3xl transition ${active ? "bg-gradient-to-br from-cyan-400/20 to-violet-500/20 text-cyan-200 shadow-[0_20px_60px_-40px_rgba(56,189,248,0.8)]" : "bg-white/5 text-slate-400 hover:bg-white/10 hover:text-white"}`}>
                <Icon className="h-6 w-6" />
              </button>
            );
          })}
        </aside>

        <PanelGroup direction="horizontal" className="flex min-h-[calc(100vh-170px)] gap-6">
          <Panel defaultSize={72} className="min-w-0">
            <div className="space-y-6">
              <section className="rounded-[2rem] bg-slate-950/75 p-6 shadow-[0_38px_120px_-70px_rgba(15,23,42,0.85)] backdrop-blur-xl">
                <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
                  <div>
                    <p className="text-xs uppercase tracking-[0.35em] text-cyan-300">Workspace</p>
                    <h2 className="mt-2 text-3xl font-semibold text-white">Conversation-first query intelligence</h2>
                  </div>
                  <div className="rounded-full bg-slate-900/80 px-4 py-2 text-sm text-slate-300 ring-1 ring-white/10">Live AI · Schema aware · Audit ready</div>
                </div>
              </section>

              <section className="space-y-6">
                {conversation.map((item, index) => (
                  <motion.article
                    key={`${item.role}-${index}`}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.35, delay: index * 0.06 }}
                    className={`rounded-[2rem] p-6 shadow-[0_50px_120px_-80px_rgba(15,23,42,0.9)] ${item.role === "user" ? "bg-cyan-500/10 ring-1 ring-cyan-400/10" : "bg-slate-900/85 ring-1 ring-white/10"}`}>
                    <div className="flex items-center justify-between gap-4">
                      <div className="flex items-center gap-3">
                        <div className={`h-10 w-10 rounded-2xl grid place-items-center text-sm font-semibold ${item.role === "user" ? "bg-cyan-500/15 text-cyan-200" : "bg-slate-800 text-slate-200"}`}>
                          {item.role === "user" ? "U" : "AI"}
                        </div>
                        <div>
                          <p className="text-sm font-semibold text-white">{item.role === "user" ? "You" : "QuerySense"}</p>
                          <p className="text-xs uppercase tracking-[0.35em] text-slate-500">{item.timestamp}</p>
                        </div>
                      </div>
                      <span className="rounded-full bg-white/5 px-3 py-1 text-[11px] uppercase tracking-[0.35em] text-slate-400">{item.role === "assistant" ? "Streaming" : "Prompt"}</span>
                    </div>
                    <h3 className="mt-5 text-xl font-semibold text-white">{item.headline}</h3>
                    <p className="mt-3 text-sm leading-7 text-slate-300">{item.body}</p>
                    {item.role === "assistant" ? (
                      <div className="mt-6 space-y-5 rounded-[1.75rem] bg-slate-900/80 p-5 ring-1 ring-white/10">
                        <div className="grid gap-4 lg:grid-cols-[1.1fr_0.9fr]">
                          <div>
                            <p className="text-xs uppercase tracking-[0.35em] text-cyan-300">Integrated insight</p>
                            <p className="mt-3 text-sm leading-7 text-slate-300">The SQL response is built from verified schema fields, with chart data surfaced directly in the conversation for immediate review.</p>
                          </div>
                          <div className="rounded-[1.75rem] bg-gradient-to-br from-cyan-500/15 to-violet-500/10 p-4">
                            <div className="h-[180px]">
                              <ResponsiveContainer width="100%" height="100%">
                                <AreaChart data={trendData} margin={{ top: 0, right: 0, left: -18, bottom: 0 }}>
                                  <defs>
                                    <linearGradient id="trendGradient" x1="0" y1="0" x2="0" y2="1">
                                      <stop offset="0%" stopColor="#38bdf8" stopOpacity={0.85} />
                                      <stop offset="100%" stopColor="#7c3aed" stopOpacity={0.12} />
                                    </linearGradient>
                                  </defs>
                                  <CartesianGrid stroke="rgba(148,163,184,0.15)" vertical={false} />
                                  <XAxis dataKey="quarter" axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 12 }} />
                                  <YAxis axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 12 }} />
                                  <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid rgba(148,163,184,0.16)', color: '#e2e8f0' }} />
                                  <Area type="monotone" dataKey="value" stroke="#38bdf8" fill="url(#trendGradient)" strokeWidth={3} />
                                </AreaChart>
                              </ResponsiveContainer>
                            </div>
                          </div>
                        </div>
                        <div className="rounded-[1.75rem] bg-slate-950/90 p-4 text-sm text-slate-300">
                          <p className="font-medium text-white">Audit-safe SQL</p>
                          <pre className="mt-4 overflow-x-auto whitespace-pre-wrap text-xs leading-6 text-slate-200">{sql}</pre>
                        </div>
                      </div>
                    ) : null}
                  </motion.article>
                ))}
              </section>

              <section className="rounded-[2rem] bg-slate-950/75 p-6 shadow-[0_40px_100px_-70px_rgba(15,23,42,0.8)] backdrop-blur-xl">
                <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <p className="text-xs uppercase tracking-[0.35em] text-cyan-300">Interactive SQL</p>
                    <h3 className="mt-2 text-2xl font-semibold text-white">Live query editor</h3>
                  </div>
                  <button className="rounded-full bg-gradient-to-r from-cyan-400 to-violet-500 px-4 py-2 text-sm font-semibold text-slate-950 transition hover:brightness-110">Apply changes</button>
                </div>
                <textarea
                  value={sql}
                  onChange={(event) => setSql(event.target.value)}
                  className="mt-6 min-h-[220px] w-full resize-none rounded-[1.75rem] border border-white/10 bg-slate-900/90 px-5 py-4 text-sm leading-6 text-slate-100 outline-none transition focus:border-cyan-400/40 focus:ring-2 focus:ring-cyan-400/15"
                />
              </section>
            </div>
          </Panel>

          <ResizeHandle className="w-2 cursor-col-resize bg-gradient-to-b from-transparent via-white/10 to-transparent" />

          <Panel defaultSize={28} className="min-w-[280px] max-w-[480px]">
            <aside className="sticky top-[120px] space-y-5 rounded-[2rem] bg-slate-950/75 p-6 shadow-[0_40px_100px_-70px_rgba(15,23,42,0.8)] backdrop-blur-xl">
              <div>
                <p className="text-xs uppercase tracking-[0.35em] text-cyan-300">Intelligence</p>
                <h3 className="mt-2 text-2xl font-semibold text-white">Right-hand control center</h3>
              </div>
              <div className="space-y-3 rounded-[1.75rem] bg-slate-900/90 p-4">
                {healthMetrics.map((metric) => (
                  <div key={metric.label} className="rounded-[1.5rem] bg-slate-950/90 p-4">
                    <div className="flex items-center justify-between gap-3">
                      <p className="text-sm text-slate-400">{metric.label}</p>
                      <span className="text-xs uppercase tracking-[0.35em] text-slate-500">{metric.detail}</span>
                    </div>
                    <p className="mt-3 text-xl font-semibold text-white">{metric.value}</p>
                  </div>
                ))}
              </div>
              <div className="rounded-[1.75rem] bg-slate-900/90 p-4">
                <p className="text-xs uppercase tracking-[0.35em] text-cyan-300">Detected intent</p>
                <p className="mt-3 text-lg font-semibold text-white">Revenue & margin analysis</p>
              </div>
              <div className="rounded-[1.75rem] bg-slate-900/90 p-4">
                <p className="text-xs uppercase tracking-[0.35em] text-cyan-300">Entities</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  {entityTags.map((entity) => (
                    <span key={entity} className="rounded-full bg-slate-950/80 px-3 py-2 text-xs text-slate-300">{entity}</span>
                  ))}
                </div>
              </div>
              <div className="rounded-[1.75rem] bg-slate-900/90 p-4">
                <p className="text-xs uppercase tracking-[0.35em] text-cyan-300">Planner</p>
                <p className="mt-3 text-sm leading-6 text-slate-300">Generate follow-ups from the current response, then sync them to your next execution plan.</p>
              </div>
              <div className="rounded-[1.75rem] bg-slate-900/90 p-4">
                <p className="text-xs uppercase tracking-[0.35em] text-cyan-300">Performance</p>
                <p className="mt-3 text-sm leading-6 text-slate-300">Execute large queries confidently with schema-aware caching and runtime controls.</p>
              </div>
            </aside>
          </Panel>
        </PanelGroup>
      </div>

      <div className="fixed bottom-6 left-1/2 z-40 w-[calc(100%-3rem)] max-w-[1180px] -translate-x-1/2 rounded-[2rem] bg-slate-950/95 p-5 shadow-[0_60px_120px_-70px_rgba(15,23,42,0.9)] ring-1 ring-white/5 backdrop-blur-xl">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="space-y-2">
            <p className="text-xs uppercase tracking-[0.35em] text-cyan-300">Prompt assistant</p>
            <p className="text-xl font-semibold text-white">One sticky input for every next-level query.</p>
          </div>
          <button className="rounded-full bg-gradient-to-r from-cyan-400 to-violet-500 px-6 py-3 font-semibold text-slate-950 transition hover:brightness-110">Run query</button>
        </div>
        <div className="mt-5 grid gap-4 sm:grid-cols-[1fr_auto]">
          <input
            type="text"
            placeholder="Ask: Show top-performing product lines by margin, filtered for last quarter."
            className="min-h-[62px] w-full rounded-[1.5rem] border border-white/10 bg-slate-900/90 px-5 text-sm text-white outline-none transition focus:border-cyan-400/40 focus:ring-2 focus:ring-cyan-400/15"
          />
          <button className="rounded-[1.5rem] bg-gradient-to-r from-cyan-400 to-violet-500 px-6 py-4 text-sm font-semibold text-slate-950 transition hover:brightness-110">Send</button>
        </div>
      </div>

      <AnimatePresence>
        {commandOpen ? (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/90 backdrop-blur-xl">
            <motion.div initial={{ y: 24, opacity: 0 }} animate={{ y: 0, opacity: 1 }} exit={{ y: 24, opacity: 0 }} className="w-full max-w-3xl rounded-[2rem] bg-slate-900/95 p-6 shadow-[0_40px_120px_-40px_rgba(15,23,42,0.9)] ring-1 ring-white/10 backdrop-blur-xl">
              <div className="flex items-center justify-between gap-4">
                <div>
                  <p className="text-xs uppercase tracking-[0.35em] text-cyan-300">Command palette</p>
                  <h2 className="mt-2 text-2xl font-semibold text-white">Quick actions</h2>
                </div>
                <button onClick={() => setCommandOpen(false)} className="rounded-full bg-white/5 px-3 py-2 text-sm text-slate-300 transition hover:bg-white/10">Close</button>
              </div>
              <input
                autoFocus
                className="mt-6 w-full rounded-[1.5rem] border border-white/10 bg-slate-950/90 px-5 py-4 text-lg text-white outline-none transition focus:border-cyan-400/40 focus:ring-2 focus:ring-cyan-400/15"
                placeholder="Search commands or jump to a view..."
              />
              <div className="mt-6 grid gap-3">
                {commandOptions.map((command) => (
                  <button
                    key={command}
                    onClick={() => setCommandOpen(false)}
                    className="flex items-center justify-between rounded-[1.75rem] border border-white/10 bg-slate-900/80 px-5 py-4 text-left text-sm text-slate-200 transition hover:bg-white/5">
                    <span>{command}</span>
                    <span className="text-xs uppercase tracking-[0.35em] text-slate-500">⌘K</span>
                  </button>
                ))}
              </div>
            </motion.div>
          </motion.div>
        ) : null}
      </AnimatePresence>
    </div>
  );
}
