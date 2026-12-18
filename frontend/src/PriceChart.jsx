import { useEffect, useMemo, useState } from "react";
import { api } from "./api.js";

const W = 800;
const H = 170;
const PAD = { top: 16, right: 84, bottom: 26, left: 72 };
const money = (v) => v.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
const money0 = (v) => v.toLocaleString("pt-BR", { style: "currency", currency: "BRL", maximumFractionDigits: 0 });
const day = (d) => d.toLocaleDateString("pt-BR", { day: "2-digit", month: "short" });
const full = (d) => d.toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });

function niceStep(raw) {
  const mag = 10 ** Math.floor(Math.log10(raw));
  const norm = raw / mag;
  return (norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 5 ? 5 : 10) * mag;
}

// Preço muda em degraus: a linha segue o último valor até a próxima mudança (step-after)
function stepPath(points, x, y, endX) {
  let d = `M${x(points[0].t)},${y(points[0].price)}`;
  for (let i = 1; i < points.length; i++) {
    d += ` H${x(points[i].t)} V${y(points[i].price)}`;
  }
  return `${d} H${endX}`;
}

export default function PriceChart({ itemId }) {
  const [points, setPoints] = useState(null);
  const [hover, setHover] = useState(null);

  useEffect(() => {
    api.history(itemId).then(
      (h) => setPoints(h.points.map((p) => ({ price: p.price, t: new Date(p.recorded_at) }))),
      () => setPoints([])
    );
  }, [itemId]);

  const scales = useMemo(() => {
    if (!points || points.length < 2) return null;
    const now = new Date();
    const t0 = points[0].t.getTime();
    const t1 = Math.max(now.getTime(), points.at(-1).t.getTime());
    const prices = points.map((p) => p.price);
    // Eixo com valores redondos (ex: 750, 850, 950) em vez de 759,32
    const rawLo = Math.min(...prices);
    const rawHi = Math.max(...prices);
    const step = niceStep((rawHi - rawLo || rawHi * 0.1) / 2);
    let lo = Math.max(0, Math.floor(rawLo / step) * step);
    let hi = Math.ceil(rawHi / step) * step;
    if (hi === lo) hi = lo + step;
    const x = (t) => PAD.left + ((t.getTime() - t0) / (t1 - t0 || 1)) * (W - PAD.left - PAD.right);
    const y = (v) => PAD.top + (1 - (v - lo) / (hi - lo)) * (H - PAD.top - PAD.bottom);
    const ticks = [lo, (lo + hi) / 2, hi];
    return { x, y, ticks, endX: x(new Date(t1)), now: new Date(t1) };
  }, [points]);

  if (points === null) return <p className="empty chart-msg">Carregando histórico…</p>;
  if (points.length < 2) {
    return <p className="empty chart-msg">Só um preço registrado até agora. O gráfico aparece quando o preço mudar.</p>;
  }

  const { x, y, ticks, endX, now } = scales;
  const last = points.at(-1);
  const min = points.reduce((a, b) => (b.price < a.price ? b : a));

  const onMove = (e) => {
    const box = e.currentTarget.getBoundingClientRect();
    const px = ((e.clientX - box.left) / box.width) * W;
    // Snap para o ponto mais próximo no eixo X
    let best = points[0];
    for (const p of points) if (Math.abs(x(p.t) - px) < Math.abs(x(best.t) - px)) best = p;
    setHover(best);
  };

  return (
    <div className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Histórico de preço: de ${money(points[0].price)} para ${money(last.price)}`}
        onPointerMove={onMove} onPointerLeave={() => setHover(null)}>
        {ticks.map((v) => (
          <g key={v}>
            <line className="grid" x1={PAD.left} x2={W - PAD.right} y1={y(v)} y2={y(v)} />
            <text className="axis" x={PAD.left - 8} y={y(v)} dy="0.32em" textAnchor="end">{money0(v)}</text>
          </g>
        ))}
        <text className="axis" x={PAD.left} y={H - 6}>{day(points[0].t)}</text>
        <text className="axis" x={W - PAD.right} y={H - 6} textAnchor="end">{day(now)}</text>

        <path className="price-line" d={stepPath(points, x, y, endX)} />
        {points.map((p) => (
          <circle key={p.t.getTime()} className="price-dot" cx={x(p.t)} cy={y(p.price)} r="4" />
        ))}

        {/* Rótulos diretos só no que importa: preço atual e mínimo */}
        <text className="label strong" x={endX + 8} y={y(last.price)} dy="0.32em">{money(last.price)}</text>
        {min !== last && (
          <text className="label" x={x(min.t)} y={y(min.price) + 18} textAnchor="middle">mín. {money(min.price)}</text>
        )}

        {hover && (
          <g pointerEvents="none">
            <line className="crosshair" x1={x(hover.t)} x2={x(hover.t)} y1={PAD.top} y2={H - PAD.bottom} />
            <circle className="price-dot active" cx={x(hover.t)} cy={y(hover.price)} r="5" />
          </g>
        )}
        <rect x={PAD.left} y={0} width={W - PAD.left - PAD.right} height={H} fill="transparent" />
      </svg>
      {hover && (
        <div className="tooltip" style={{ left: `${(x(hover.t) / W) * 100}%` }}>
          <strong>{money(hover.price)}</strong>
          <span>{full(hover.t)}</span>
        </div>
      )}
      <details>
        <summary>Ver tabela</summary>
        <table>
          <thead><tr><th>Data</th><th>Preço</th></tr></thead>
          <tbody>
            {[...points].reverse().map((p) => (
              <tr key={p.t.getTime()}><td>{full(p.t)}</td><td>{money(p.price)}</td></tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  );
}
