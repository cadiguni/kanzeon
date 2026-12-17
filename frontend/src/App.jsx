import { useEffect, useState } from "react";

const API = import.meta.env.VITE_API_URL ?? "http://localhost:8000";
const SOURCES = [
  { id: "", label: "Tudo" },
  { id: "steam", label: "Ofertas Steam" },
  { id: "skins", label: "Skins CS" },
  { id: "news", label: "Notícias" },
];

export default function App() {
  const [source, setSource] = useState("");
  const [items, setItems] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    const qs = source ? `?source=${source}` : "";
    fetch(`${API}/items${qs}`)
      .then((r) => r.json())
      .then(setItems)
      .catch(() => setError("API fora do ar"));
  }, [source]);

  return (
    <main style={{ fontFamily: "system-ui", maxWidth: 800, margin: "2rem auto" }}>
      <h1>radar</h1>
      <nav style={{ display: "flex", gap: 8 }}>
        {SOURCES.map((s) => (
          <button key={s.id} onClick={() => setSource(s.id)} disabled={source === s.id}>
            {s.label}
          </button>
        ))}
      </nav>
      {error && <p>{error}</p>}
      {!error && items.length === 0 && <p>Nada coletado ainda. Os coletores chegam no passo 2.</p>}
      <ul>
        {items.map((i) => (
          <li key={i.id}>
            <a href={i.url} target="_blank" rel="noreferrer">{i.title}</a>
            {i.price != null && ` · ${i.price}`}
            {i.discount_percent != null && ` (-${i.discount_percent}%)`}
          </li>
        ))}
      </ul>
    </main>
  );
}
