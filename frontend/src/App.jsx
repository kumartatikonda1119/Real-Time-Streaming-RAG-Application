import { useMemo, useRef, useState } from "react";

const BACKEND_HTTP =
  import.meta.env.VITE_BACKEND_URL || "http://localhost:8000";
const BACKEND_WS =
  (import.meta.env.VITE_WS_URL || "ws://localhost:8000") + "/query";

export default function App() {
  const [query, setQuery] = useState("");
  const [answer, setAnswer] = useState("");
  const [citations, setCitations] = useState([]);
  const [status, setStatus] = useState("idle");
  const [ttft, setTtft] = useState(null);
  const [uploadStatus, setUploadStatus] = useState("");
  const fileRef = useRef(null);

  const canSend = useMemo(
    () => query.trim().length > 0 && status !== "streaming",
    [query, status],
  );

  const ask = () => {
    if (!query.trim()) return;
    setStatus("connecting");
    setAnswer("");
    setCitations([]);
    setTtft(null);

    const socket = new WebSocket(BACKEND_WS);

    socket.onopen = () => {
      setStatus("retrieving");
      socket.send(JSON.stringify({ query: query.trim(), top_k: 4 }));
    };

    socket.onmessage = (event) => {
      const message = JSON.parse(event.data);

      if (message.type === "status") {
        setStatus(message.payload);
      }
      if (message.type === "citation") {
        setCitations((prev) => [...prev, message.payload]);
      }
      if (message.type === "metric") {
        setTtft(message.payload.ttft_ms);
      }
      if (message.type === "token") {
        setStatus("streaming");
        setAnswer((prev) => prev + message.payload);
      }
      if (message.type === "done") {
        setStatus("done");
        socket.close();
      }
      if (message.type === "error") {
        setStatus("error");
        setAnswer((prev) => prev + "\n[Error] " + message.payload);
        socket.close();
      }
    };

    socket.onerror = () => {
      setStatus("error");
      setAnswer((prev) => prev + "\n[Error] Connection failure");
    };
  };

  const ingest = async () => {
    const file = fileRef.current?.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    setUploadStatus("Uploading...");
    try {
      const response = await fetch(`${BACKEND_HTTP}/ingest`, {
        method: "POST",
        body: formData,
      });
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(payload.detail || "Upload failed");
      }
      setUploadStatus(`Queued: ${payload.document_id}`);
    } catch (error) {
      setUploadStatus(`Failed: ${error.message}`);
    }
  };

  return (
    <main className="container">
      <h1>Real-Time Streaming RAG</h1>

      <section className="panel">
        <h2>Document Ingestion</h2>
        <div className="row">
          <input ref={fileRef} type="file" accept=".txt,.pdf" />
          <button onClick={ingest}>Ingest</button>
        </div>
        <p className="meta">
          {uploadStatus || "Submit a TXT or PDF file to queue ingestion."}
        </p>
      </section>

      <section className="panel">
        <h2>Ask a Question</h2>
        <div className="row">
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Ask about your indexed documents..."
          />
          <button disabled={!canSend} onClick={ask}>
            Send
          </button>
        </div>
        <p className="meta">
          Status: {status} {ttft !== null ? `| TTFT: ${ttft} ms` : ""}
        </p>
        <pre className="answer">
          {answer || "Streaming answer appears here..."}
        </pre>
      </section>

      <section className="panel">
        <h2>Citations</h2>
        {citations.length === 0 ? (
          <p className="meta">
            Citations will appear in real time during streaming.
          </p>
        ) : (
          <ul>
            {citations.map((citation) => (
              <li key={citation.id}>
                {citation.rank}. {citation.source} (chunk {citation.chunk_index}
                , score {citation.score.toFixed(4)})
              </li>
            ))}
          </ul>
        )}
      </section>
    </main>
  );
}
