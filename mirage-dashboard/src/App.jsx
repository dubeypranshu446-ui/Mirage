import React, { useState, useRef, useEffect } from 'react';

function App() {
  const [query, setQuery] = useState("");
  const [classification, setClassification] = useState("Monitoring incoming query stream...");
  const [decoyData, setDecoyData] = useState("Decoy generator idle.");
  const [isStreaming, setIsStreaming] = useState(false);
  const [threatLogs, setThreatLogs] = useState([]);

  const abortControllerRef = useRef(null);

  // Poll the backend for new threat logs every 3 seconds
  useEffect(() => {
    const fetchLogs = async () => {
      try {
        const response = await fetch("/api/logs");
        if (response.ok) {
          const data = await response.json();
          setThreatLogs(data);
        }
      } catch (error) {
        console.error("Failed to fetch threat logs.");
      }
    };

    fetchLogs();
    const intervalId = setInterval(fetchLogs, 3000);
    return () => clearInterval(intervalId);
  }, []);

  const handleAttack = async (e) => {
    e.preventDefault();
    if (!query) return;

    setClassification("Analyzing payload...");
    setDecoyData("Establishing connection...");
    setIsStreaming(true);

    abortControllerRef.current = new AbortController();

    try {
      const response = await fetch("/api/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: query }),
        signal: abortControllerRef.current.signal,
      });

      setClassification("THREAT DETECTED - ROUTED TO HONEYPOT / TARPIT");
      setDecoyData("");

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        const chunk = decoder.decode(value, { stream: true });
        setDecoyData((prev) => prev + chunk);
      }

    } catch (error) {
      if (error.name === "AbortError") {
        setClassification("CONNECTION SEVERED BY SOC DEFENDER");
        setDecoyData((prev) => prev + "\n\n[!] CRITICAL: NETWORK SOCKET CLOSED. TARPIT TERMINATED.");
      } else {
        setClassification("NETWORK ERROR");
        setDecoyData("Failed to reach FastAPI. Is your Python server running on port 8000?");
      }
    } finally {
      setIsStreaming(false);
    }
  };

  const handleKillConnection = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
  };

  const searchParams = new URLSearchParams(window.location.search);
  const viewMode = searchParams.get("view"); // can be "attacker", "soc", or null (shows all)

  return (
    <div className="flex flex-col h-screen bg-gray-900 text-white font-sans overflow-hidden">

      {/* TOP HALF: ATTACK & DEFENSE PANELS */}
      <div className={`flex ${viewMode === 'soc' ? 'h-1/2' : (viewMode === 'attacker' ? 'h-full' : 'h-3/5')} border-b border-gray-700`}>

        {/* ATTACKER TERMINAL */}
        {viewMode !== 'soc' && (
          <div className={`${viewMode === 'attacker' ? 'w-full' : 'w-1/2'} flex flex-col border-r border-gray-700 bg-black p-6`}>
            <h2 className="text-red-500 font-bold text-xl mb-4 tracking-widest">/// ATTACKER TERMINAL</h2>
            <div className="flex-grow border border-gray-800 bg-gray-950 p-4 rounded-md font-mono text-sm text-green-400 overflow-y-auto shadow-inner flex flex-col">
              <div className="flex-grow overflow-y-auto whitespace-pre-wrap">
                <p className="opacity-50">root@mirage-target:~# System ready.</p>

                {/* Displaying the synthetic data to deceive the hacker */}
                {decoyData !== "Decoy generator idle." && decoyData !== "Establishing connection..." && (
                  <div className="mt-4">
                    <p className="text-yellow-500 mb-2">Executing query...</p>
                    <p className="text-green-300">{decoyData}</p>
                  </div>
                )}

              </div>
              <form onSubmit={handleAttack} className="mt-4 flex items-center gap-2">
                <span className="text-red-500 font-bold">root@mirage:~#</span>
                <input
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  className="flex-grow bg-transparent border-none outline-none text-green-400 font-mono"
                  placeholder="Enter SQL injection payload..."
                  autoFocus
                  disabled={isStreaming}
                />
                <button type="submit" className="hidden">Send</button>
              </form>
            </div>
          </div>
        )}

        {/* SOC TELEMETRY */}
        {viewMode !== 'attacker' && (
          <div className={`${viewMode === 'soc' ? 'w-full' : 'w-1/2'} flex flex-col p-6 bg-gray-900`}>
            <div className="flex justify-between items-center mb-4">
              <h2 className="text-blue-400 font-bold text-xl tracking-widest">/// SOC TELEMETRY</h2>
              {isStreaming && (
                <button
                  onClick={handleKillConnection}
                  className="bg-red-600 hover:bg-red-700 text-white font-bold py-1 px-4 rounded text-sm tracking-wider shadow-lg border border-red-500 transition-all animate-pulse"
                >
                  [ KILL CONNECTION ]
                </button>
              )}
            </div>
            <div className="flex-grow flex flex-col gap-4">
              <div className="h-1/4 border border-gray-700 bg-gray-800 rounded-md p-4 overflow-y-auto">
                <h3 className="text-gray-400 text-xs uppercase mb-1">Live AI Classification</h3>
                <p className="text-blue-300 text-sm font-mono">{classification}</p>
              </div>
              <div className="h-3/4 border border-gray-700 bg-gray-800 rounded-md p-4 overflow-y-auto font-mono text-xs text-yellow-300 whitespace-pre-wrap">
                <h3 className="text-gray-400 text-xs uppercase mb-2">Synthetic Decoy Stream</h3>
                {decoyData}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* BOTTOM HALF: THREAT INTEL DATABASE */}
      {viewMode !== 'attacker' && (
        <div className={`${viewMode === 'soc' ? 'h-1/2' : 'h-2/5'} flex flex-col p-6 bg-gray-950 overflow-hidden`}>
          <h2 className="text-purple-400 font-bold text-xl mb-4 tracking-widest">/// THREAT INTELLIGENCE LOGS</h2>
          <div className="flex-grow overflow-y-auto border border-gray-800 rounded-md bg-gray-900">
            <table className="w-full text-left text-sm text-gray-300 font-mono">
              <thead className="bg-gray-800 sticky top-0">
                <tr>
                  <th className="p-3">ID</th>
                  <th className="p-3">TIMESTAMP</th>
                  <th className="p-3">INTERCEPTED PAYLOAD</th>
                  <th className="p-3">DEFENSE ROUTE</th>
                  <th className="p-3">SOURCE IP</th>
                  <th className="p-3">REALISM SCORE</th>
                </tr>
              </thead>
              <tbody>
                {threatLogs.map((log) => (
                  <tr key={log.id} className="border-b border-gray-800 hover:bg-gray-800 transition-colors">
                    <td className="p-3 text-gray-500">#{log.id}</td>
                    <td className="p-3 text-gray-400">{log.timestamp}</td>
                    <td className="p-3 text-red-400">{log.hacker_query}</td>
                    <td className="p-3 text-blue-400">{log.route}</td>
                    <td className="p-3 text-yellow-400">{log.attacker_ip || "unknown"}</td>
                    <td className="p-3 text-green-400">
                      {log.similarity_score != null
                        ? `${(log.similarity_score <= 1 ? log.similarity_score * 100 : log.similarity_score).toFixed(1)}%`
                        : "N/A"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;