import { useEffect, useState } from "react";
import { api } from "./api.js";

const money = (v) => v.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
const EMPTY = { term: "", max_price: "", source: "skins" };

export default function AlertsPanel({ onChange }) {
  const [alerts, setAlerts] = useState([]);
  const [hits, setHits] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState(null);
  const [channels, setChannels] = useState([]);
  const [testResult, setTestResult] = useState(null);

  const load = () => {
    api.alerts().then(setAlerts, () => {});
    api.hits().then(setHits, () => {});
    api.settings().then((s) => setChannels(s.notification_channels ?? []), () => {});
  };

  const testNotification = async () => {
    try {
      const { sent } = await api.testNotification();
      setTestResult(sent.length ? `Enviado para ${sent.join(" e ")}` : "Falhou, confira o .env");
    } catch {
      setTestResult("Nenhum canal configurado no .env");
    }
  };

  useEffect(() => {
    load();
    // Abrir o painel conta como ter visto os alertas novos
    api.markHitsSeen().then(onChange, () => {});
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const submit = async (e) => {
    e.preventDefault();
    try {
      await api.createAlert({ term: form.term, max_price: Number(form.max_price), source: form.source || null });
      setForm(EMPTY);
      setError(null);
      load();
    } catch {
      setError("Confira o termo (mínimo 2 letras) e o preço.");
    }
  };

  const remove = async (id) => {
    await api.deleteAlert(id);
    load();
    onChange();
  };

  return (
    <section className="alerts">
      <form onSubmit={submit}>
        <input placeholder="Termo, ex: karambit" value={form.term} onChange={(e) => setForm({ ...form, term: e.target.value })} required />
        <input type="number" min="1" step="0.01" placeholder="Até R$" value={form.max_price} onChange={(e) => setForm({ ...form, max_price: e.target.value })} required />
        <select value={form.source} onChange={(e) => setForm({ ...form, source: e.target.value })}>
          <option value="skins">Facas CS</option>
          <option value="steam">Steam</option>
          <option value="">Qualquer</option>
        </select>
        <button type="submit">Criar alerta</button>
      </form>
      {error && <p className="error">{error}</p>}
      <p className="empty">
        {channels.length ? `Avisos vão para: ${channels.join(" e ")}. ` : "Configure Telegram ou Discord no .env para receber avisos fora da tela. "}
        {channels.length > 0 && <button className="link" onClick={testNotification}>Testar notificação</button>}
        {testResult && <span> {testResult}</span>}
      </p>

      <div className="alert-list">
        {alerts.map((a) => (
          <span key={a.id} className="chip">
            {a.term} até {money(a.max_price)}
            <button className="x" title="Apagar" onClick={() => remove(a.id)}>×</button>
          </span>
        ))}
        {alerts.length === 0 && <p className="empty">Nenhum alerta ainda. Crie um acima.</p>}
      </div>

      {hits.length > 0 && (
        <ul className="feed">
          {hits.map((h) => (
            <li key={h.id} className={h.seen ? "card" : "card new"}>
              <span className="tag">{h.alert.term}</span>
              <a href={h.item.url} target="_blank" rel="noreferrer">{h.item.title}</a>
              <span className="meta"><strong>{money(h.price)}</strong></span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
