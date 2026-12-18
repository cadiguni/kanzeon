import { useEffect, useState } from "react";
import { api } from "./api.js";

const SPORTS = [
  { id: "", label: "Tudo" },
  { id: "futebol", label: "Futebol" },
  { id: "ufc", label: "UFC" },
  { id: "f1", label: "F1" },
  { id: "cs", label: "CS" },
];

const dayLabel = (d) => d.toLocaleDateString("pt-BR", { weekday: "long", day: "2-digit", month: "long" });
const hour = (d) => d.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });

function groupByDay(events) {
  const groups = new Map();
  for (const e of events) {
    const when = new Date(e.starts_at);
    const key = when.toDateString();
    if (!groups.has(key)) groups.set(key, { label: dayLabel(when), events: [] });
    groups.get(key).events.push({ ...e, when });
  }
  return [...groups.values()];
}

export default function Agenda() {
  const [sport, setSport] = useState("");
  const [events, setEvents] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    api.events({ sport }).then(setEvents, () => setError("API fora do ar"));
  }, [sport]);

  const now = Date.now();

  return (
    <section>
      <div className="chips">
        {SPORTS.map((s) => (
          <button key={s.id} className={sport === s.id ? "chip active" : "chip"} onClick={() => setSport(s.id)}>
            {s.label}
          </button>
        ))}
      </div>
      {error && <p className="empty">{error}</p>}
      {!error && events.length === 0 && <p className="empty">Nenhum compromisso nos próximos 30 dias.</p>}
      {groupByDay(events).map((day) => (
        <div key={day.label} className="day">
          <h3>{day.label}</h3>
          <ul className="feed">
            {day.events.map((e) => (
              <li key={e.id} className={e.when.getTime() <= now ? "card live" : "card"}>
                <span className={`tag tag-sport-${e.sport}`}>{e.sport}</span>
                {e.url ? <a href={e.url} target="_blank" rel="noreferrer">{e.title}</a> : <span>{e.title}</span>}
                <span className="meta">
                  {e.details && <span>{e.details}</span>}
                  <strong>{e.when.getTime() <= now ? "Ao vivo" : hour(e.when)}</strong>
                </span>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </section>
  );
}
