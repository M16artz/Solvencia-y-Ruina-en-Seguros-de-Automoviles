import { useId } from 'react';
import type { Schema } from '../../../api/client';
import { formatThousands } from '../scenario';

type Evento = Schema['Evento'];

/** "$20.000", "−$3.000": los montos del motor, redondeados al peso. */
export const money = (v: number) => (v < 0 ? '−' : '') + '$' + formatThousands(Math.abs(v));
/** Un decimal con coma: 2.25 → "2,3". */
export const dec1 = (v: number) => v.toFixed(1).replace('.', ',');

export interface EscenaProps {
  /** Eventos del motor ya recortados en la quiebra (si la hay). */
  eventos: Evento[];
  /** Índice del evento actual. */
  actual: number;
  horizonte: number;
  capital: number;
  tiempoRuina: number | null;
  terminado: boolean;
  playing: boolean;
}

/** Escena del paso 1: carretera, caja año por año, últimos reclamos y tanque. */
export function Escena(p: EscenaProps) {
  const ev = p.eventos[p.actual];
  const vistos = p.eventos.slice(0, p.actual + 1);
  const choques = vistos.flatMap((e, i) => (e.evento === 'siniestro' ? [i] : []));
  const quiebra = p.terminado && p.tiempoRuina !== null;
  return (
    <section
      className={`scene un-futuro${p.playing ? ' playing' : ''}`}
      aria-label="Un futuro: choques, reclamos y caja"
    >
      <div>
        <div className="road">
          <p className="col-label">La carretera</p>
          <Carretera
            choque={ev.evento === 'siniestro' ? p.actual : null}
            monto={ev.monto}
            quiebra={quiebra}
          />
        </div>
        <div className="chart">
          <p className="col-label">La caja, año por año</p>
          <Grafico {...p} />
        </div>
      </div>
      <div className="tickets">
        <p className="col-label">Últimos reclamos</p>
        <ol className="ticket-list" aria-label="Últimos reclamos pagados">
          {choques
            .slice(-3)
            .reverse()
            .map((i, k) => (
              <li key={i} className={`ticket${k === 0 && i === p.actual ? ' new' : ''}`}>
                <small>nº {p.eventos[i].cantidad_siniestros}</small>
                <b>{money(p.eventos[i].monto)}</b>
              </li>
            ))}
        </ol>
        <p className="more-count num">
          {choques.length === 0
            ? 'Aún no hay reclamos.'
            : (choques.length > 3 ? `+${choques.length - 3} reclamos más\n` : '') +
              `${money(ev.siniestros_acumulados)} pagados en total`}
        </p>
      </div>
      <div className="tank-col">
        <p className="col-label">La caja</p>
        <div className={`cash${ev.reserva < 0 ? ' neg' : ''}`}>{money(ev.reserva)}</div>
        <Tanque eventos={p.eventos} reserva={ev.reserva} playing={p.playing} />
        <p className={`status${p.terminado ? (quiebra ? ' bad' : ' good') : ''}`} role="status">
          {p.terminado
            ? quiebra
              ? `Quiebra en el año ${dec1(p.tiempoRuina!)}`
              : `Aguanta los ${p.horizonte} años`
            : ''}
        </p>
      </div>
    </section>
  );
}

/** Mensaje dentro de la escena mientras no hay futuro (cargando o error). */
export function EscenaMensaje({ error }: { error?: string }) {
  return (
    <section className="scene un-futuro un-futuro-msg" aria-label="Un futuro: choques, reclamos y caja">
      {error ? (
        <p className="msg err" role="alert">
          No se pudo simular este futuro. {error}
        </p>
      ) : (
        <p className="msg">Simulando este futuro en el motor…</p>
      )}
    </section>
  );
}

const CAR_COLORS = ['#e9b949', '#7fb3d5', '#f2f0ea', '#d98c6a', '#9cc5a1'];

function Auto({ color, flip, transform }: { color: string; flip?: boolean; transform?: string }) {
  return (
    <g transform={transform}>
      <g transform={flip ? 'scale(-1 1)' : undefined}>
        <path
          d="M -40 -7 Q -40 -19 -28 -19 L -16 -19 L -7 -31 L 17 -31 L 28 -19 L 35 -19 Q 42 -19 42 -9 L 42 -5 L -40 -5 Z"
          fill={color}
          stroke="#1d1f21"
          strokeWidth={2}
        />
        <path d="M -3 -27 L 15 -27 L 22 -20 L -9 -20 Z" fill="#dfe8ec" />
        <circle cx={-22} cy={-4} r={8} fill="#1d1f21" />
        <circle cx={24} cy={-4} r={8} fill="#1d1f21" />
      </g>
    </g>
  );
}

function star(r: number) {
  const p: string[] = [];
  for (let k = 0; k < 14; k++) {
    const a = (k / 14) * Math.PI * 2;
    const rr = k % 2 ? r * 0.5 : r;
    p.push(`${(Math.cos(a) * rr).toFixed(1)},${(Math.sin(a) * rr).toFixed(1)}`);
  }
  return p.join(' ');
}

/** Carretera vista de lado; el estallido es el choque actual, más grande cuanto más caro. */
function Carretera({ choque, monto, quiebra }: { choque: number | null; monto: number; quiebra: boolean }) {
  const r = 14 + 30 * Math.sqrt(Math.min(monto, 12000) / 12000);
  const x = quiebra ? 380 : 70 + ((choque ?? 0) * 331) % 620;
  // Cada carril repite sus autos cada 860 unidades para que el desplazamiento sea continuo.
  const carril = (lejos: boolean) =>
    [0, 1, 2].flatMap((i) => {
      const x0 = ((i * 2 + (lejos ? 1 : 0)) * 173) % 860;
      const color = CAR_COLORS[(i * 2 + (lejos ? 1 : 0)) % 5];
      return [x0, x0 + (lejos ? 860 : -860)].map((xx) => (
        <Auto
          key={`${i}-${xx}`}
          color={color}
          flip={lejos}
          transform={`translate(${xx} ${lejos ? 80 : 116}) scale(${lejos ? 0.8 : 1})`}
        />
      ));
    });
  return (
    <svg
      viewBox="0 30 760 100"
      role="img"
      aria-label="Carretera vista de lado. Cada estallido es un choque; más grande cuanto más caro."
    >
      <rect x={0} y={46} width={760} height={6} fill="#a39b88" />
      <rect x={0} y={52} width={760} height={70} rx={6} fill="#3a3d40" />
      <line x1={12} x2={748} y1={87} y2={87} stroke="#f6f3ec" strokeWidth={3} strokeDasharray="28 22" />
      <g className="lane far">{carril(true)}</g>
      <g className="lane near">{carril(false)}</g>
      {choque !== null && (
        <g key={choque} className="crash" transform={`translate(${x} 98)`}>
          <Auto color="#e9b949" transform="translate(-40 14) rotate(-7)" />
          <Auto color="#7fb3d5" flip transform="translate(40 14) rotate(7)" />
          <g transform="translate(0 -12)">
            <polygon points={star(r)} fill="#b3261e" />
            <polygon points={star(r * 0.55)} fill="#ffd54a" />
          </g>
        </g>
      )}
    </svg>
  );
}

/** Línea de la caja con los valores del motor; cada choque baja de reserva_anterior a reserva. */
function Grafico({ eventos, actual, horizonte, capital }: EscenaProps) {
  const valores = eventos.flatMap((e) => [e.reserva_anterior, e.reserva]);
  const maxU = Math.max(...valores) * 1.08;
  const minU = Math.min(0, ...valores) - 6000;
  const x = (t: number) => 92 + (t / horizonte) * 656;
  const y = (v: number) => 8 + ((maxU - v) / (maxU - minU)) * 140;
  const puntos = eventos
    .slice(0, actual + 1)
    .flatMap((e) =>
      e.evento === 'siniestro'
        ? [[e.tiempo, e.reserva_anterior] as const, [e.tiempo, e.reserva] as const]
        : [[e.tiempo, e.reserva] as const],
    );
  const ev = eventos[actual];
  const anios = Array.from({ length: Math.floor(horizonte) + 1 }, (_, k) => k);
  return (
    <svg viewBox="0 0 760 176" role="img" aria-label="Línea de la caja en el tiempo. La línea roja es $0.">
      {anios.map((k) => (
        <g key={k}>
          <line x1={x(k)} x2={x(k)} y1={4} y2={152} stroke="#e2dccd" />
          <text
            x={x(k)}
            y={172}
            fontSize={16}
            fill="#4f5559"
            textAnchor={k === 0 ? 'start' : k === horizonte ? 'end' : 'middle'}
          >
            {k === horizonte ? `${k} años` : k}
          </text>
        </g>
      ))}
      <line x1={x(0)} x2={x(horizonte)} y1={y(0)} y2={y(0)} stroke="#b3261e" strokeWidth={2.5} />
      <text x={80} y={y(0) + 6} fontSize={16} fontWeight={700} fill="#b3261e" textAnchor="end">
        $0
      </text>
      {capital > 0 && (
        <text x={80} y={y(capital) + 6} fontSize={16} fill="#4f5559" textAnchor="end">
          {money(capital)}
        </text>
      )}
      <polyline
        fill="none"
        stroke="#1d6b45"
        strokeWidth={3}
        strokeLinejoin="round"
        points={puntos.map(([t, v]) => `${x(t).toFixed(1)},${y(v).toFixed(1)}`).join(' ')}
      />
      {eventos.slice(0, actual + 1).map((e, i) =>
        e.evento === 'siniestro' ? (
          <circle key={i} className="crash-mark" cx={x(e.tiempo)} cy={y(e.reserva)} r={3.5} fill="#b3261e" />
        ) : null,
      )}
      <circle
        r={7}
        stroke="#fffdf8"
        strokeWidth={2}
        cx={x(ev.tiempo)}
        cy={y(ev.reserva)}
        fill={ev.reserva < 0 ? '#b3261e' : '#1d6b45'}
      />
    </svg>
  );
}

/** Tanque de la caja: nivel relativo al máximo que alcanza este futuro. */
function Tanque({ eventos, reserva, playing }: { eventos: Evento[]; reserva: number; playing: boolean }) {
  const clipId = `tank-${useId().replace(/[^a-zA-Z0-9_-]/g, '')}`;
  const maxU = Math.max(...eventos.map((e) => e.reserva)) * 1.06;
  const top = 34;
  const h = 192;
  const x0 = 8;
  const w = 134;
  const yy = top + 6 + (h - 12) * (1 - Math.max(0, Math.min(1, maxU > 0 ? reserva / maxU : 0)));
  const bottom = top + h - 6;
  return (
    <svg viewBox="0 0 150 240" preserveAspectRatio="xMinYMid meet" aria-hidden="true">
      <rect x={x0} y={top} width={w} height={h} rx={16} fill="#fffdf8" stroke="#1d1f21" strokeWidth={3} />
      <clipPath id={clipId}>
        <rect x={x0 + 6} y={top + 6} width={w - 12} height={h - 12} rx={11} />
      </clipPath>
      <rect
        x={x0 + 6}
        y={yy}
        width={w - 12}
        height={Math.max(0, bottom - yy)}
        fill="#2e8b5e"
        clipPath={`url(#${clipId})`}
      />
      <rect x={x0} y={top + h + 4} width={w} height={6} fill="#b3261e" />
      <path d={`M ${x0 + 40} 8 H ${x0 + 70} V 26`} stroke="#1d1f21" strokeWidth={6} fill="none" />
      {playing && <circle className="drop" cx={x0 + 70} cy={28} r={4} fill="#2e8b5e" />}
    </svg>
  );
}
