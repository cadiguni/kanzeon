import { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";
import Agenda from "./Agenda.jsx";
import AlertsPanel from "./AlertsPanel.jsx";
import PriceChart from "./PriceChart.jsx";
import "./styles.css";

const SOURCES = [
  { id: "", label: "Tudo" },
  { id: "steam", label: "Ofertas Steam" },
  { id: "skins", label: "Facas CS" },
  { id: "news", label: "Notícias" },
];
const TEAM_CATEGORY = "meu-time";

const money = (v) => v.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
const date = (v) => (v ? new Date(v).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" }) : "");

function ItemCard({ item }) {
  const [open, setOpen] = useState(false);
  return (
    <li className="card">
      <span className={`tag tag-${item.source}`}>{item.category === TEAM_CATEGORY ? "meu time" : item.category}</span>
      <a href={item.url} target="_blank" rel="noreferrer">{item.title}</a>
      <span className="meta">
        {item.price != null && <strong>{money(item.price)}</strong>}
        {item.discount_percent ? <span className="discount">-{item.discount_percent}%</span> : null}
        {item.source === "news" && date(item.published_at ?? item.collected_at)}
        {item.price != null && (
          <button className="link" onClick={() => setOpen((v) => !v)} aria-expanded={open}>
            {open ? "fechar" : "histórico"}
          </button>
        )}
      </span>
      {open && <PriceChart itemId={item.id} />}
    </li>
  );
}

export default function App() {
  const [filters, setFilters] = useState({ source: "", category: "", q: "", max_price: "" });
  const [items, setItems] = useState([]);
  const [categories, setCategories] = useState([]);
  const [error, setError] = useState(null);
  const [showAlerts, setShowAlerts] = useState(false);
  const [unseen, setUnseen] = useState(0);
  const [team, setTeam] = useState(null);
  // feed ou agenda; /#agenda abre direto na agenda
  const [view, setView] = useState(() => (window.location.hash === "#agenda" ? "agenda" : "feed"));

  const set = (patch) => {
    setView("feed");
    setFilters((f) => ({ ...f, ...patch }));
  };

  useEffect(() => {
    const timer = setTimeout(() => {
      api.items(filters).then(setItems, () => setError("API fora do ar"));
    }, 250); // espera o usuário parar de digitar
    return () => clearTimeout(timer);
  }, [filters]);

  const refreshUnseen = useCallback(() => {
    api.hits().then((hits) => setUnseen(hits.filter((h) => !h.seen).length), () => {});
  }, []);

  useEffect(() => {
    api.categories().then(setCategories, () => {});
    api.settings().then((s) => setTeam(s.favorite_team), () => {});
    refreshUnseen();
    const timer = setInterval(refreshUnseen, 60_000);
    return () => clearInterval(timer);
  }, [refreshUnseen]);

  const onAgenda = view === "agenda";
  const onTeamTab = !onAgenda && filters.source === "news" && filters.category === TEAM_CATEGORY;
  const visibleCategories = categories.filter(
    (c) => (!filters.source || c.source === filters.source) && c.category !== TEAM_CATEGORY
  );
  const priced = filters.source !== "news";

  return (
    <main>
      <header>
        <h1>kanzeon</h1>
        <button className="bell" onClick={() => setShowAlerts((v) => !v)}>
          Alertas {unseen > 0 && <span className="badge">{unseen}</span>}
        </button>
      </header>

      {showAlerts && <AlertsPanel onChange={refreshUnseen} />}

      <nav className="tabs">
        {SOURCES.map((s) => (
          <button key={s.id} className={filters.source === s.id && !onTeamTab && !onAgenda ? "active" : ""} onClick={() => set({ source: s.id, category: "" })}>
            {s.label}
          </button>
        ))}
        <button className={onAgenda ? "active" : ""} onClick={() => setView("agenda")}>
          Agenda
        </button>
        {team && (
          <button className={onTeamTab ? "active team" : "team"} onClick={() => set({ source: "news", category: TEAM_CATEGORY })}>
            {team}
          </button>
        )}
      </nav>

      {onAgenda ? <Agenda /> : <>
      <div className="filters">
        <input placeholder="Buscar no título" value={filters.q} onChange={(e) => set({ q: e.target.value })} />
        {priced && (
          <input type="number" min="0" placeholder="Preço máx. (R$)" value={filters.max_price} onChange={(e) => set({ max_price: e.target.value })} />
        )}
      </div>

      {!onTeamTab && <div className="chips">
        {visibleCategories.map((c) => (
          <button
            key={`${c.source}-${c.category}`}
            className={filters.category === c.category ? "chip active" : "chip"}
            onClick={() => set({ category: filters.category === c.category ? "" : c.category })}
          >
            {c.category} <small>{c.count}</small>
          </button>
        ))}
      </div>}

      {error && <p className="empty">{error}</p>}
      {!error && items.length === 0 && <p className="empty">Nada por aqui. Ajuste os filtros ou espere a próxima coleta.</p>}
      <ul className="feed">
        {items.map((i) => <ItemCard key={i.id} item={i} />)}
      </ul>
      </>}
    </main>
  );
}
