import { useEffect, useMemo, useState } from 'react';
import { Play, Pause, RotateCcw, SkipBack, SkipForward } from 'lucide-react';
import type { Data } from 'plotly.js-dist-min';
import { useQueryClient } from '@tanstack/react-query';
import { api, type Schema, type Trajectory } from '../api/client';
import { useRun } from '../hooks/queries';
import { useLab, usePlayback } from '../stores/lab';
import {
  Panel,
  Formula,
  NumberControl,
  Metric,
  Feedback,
  MetadataView,
  Empty,
  DataTable,
  Notice,
  fmt,
} from '../components/ui';
import Chart, { colors } from '../components/ScientificChart';

// Codificación visual de los puntos del motor: crecimiento lineal y salto vertical.
export function plotEvents(events: Schema['Evento'][]) {
  const x: number[] = [],
    y: number[] = [];
  for (const p of events) {
    if (p.evento === 'siniestro') {
      x.push(p.tiempo);
      y.push(p.reserva_anterior);
    }
    x.push(p.tiempo);
    y.push(p.reserva);
  }
  return { x, y };
}

export default function SimulationEngine() {
  const { seed, capital, mode, animations, presentation, set } = useLab();
  const { index, playing, speed, seek, play, setSpeed, reset } = usePlayback();
  const [policy, setPolicy] = useState<'fija' | 'variable'>('fija');
  const [compare, setCompare] = useState(true);
  const client = useQueryClient();
  const previous = client.getQueryData<Trajectory>(['trajectory', 'result']);
  const run = useRun('trajectory', api.trajectory);
  const data = run.data ?? previous;
  const series = data?.resultados.series;
  const selected = series?.find((s) => s.politica === policy);
  const max = Math.max(0, (selected?.eventos.length ?? 1) - 1);
  const current = selected?.eventos[Math.min(index, max)];
  useEffect(() => {
    if (!playing || !animations) return;
    if (index >= max) {
      play(false);
      return;
    }
    const timer = window.setTimeout(() => seek(index + 1, max), 700 / speed);
    return () => window.clearTimeout(timer);
  }, [index, max, playing, animations, speed, seek, play]);
  useEffect(() => () => play(false), [play]);
  const traces = useMemo<Data[]>(
    () =>
      (series ?? [])
        .filter((s) => compare || s.politica === policy)
        .map((s) => ({
          type: 'scatter',
          mode: 'lines',
          ...plotEvents(s.eventos.slice(0, index + 1)),
          name: s.politica === 'fija' ? 'Prima fija' : 'Prima variable',
          line: {
            color: s.politica === 'fija' ? colors.fixed : colors.variable,
            dash: s.politica === 'fija' ? 'solid' : 'dash',
            width: 2.5,
          },
        })),
    [series, index, compare, policy],
  );
  return (
    <>
      <div className="simulation-toolbar">
        <form
          className="inline-form"
          onSubmit={(e) => {
            e.preventDefault();
            reset();
            run.mutate({ semilla: seed, capital, politica: policy });
          }}
        >
          <NumberControl
            label="Semilla"
            value={seed}
            onChange={(v) => set({ seed: v })}
            min={1}
            max={2147483646}
            disabled={mode === 'official'}
          />
          <NumberControl
            label="Capital inicial"
            unit="USD"
            value={capital}
            onChange={(v) => set({ capital: v })}
            min={0}
            max={1000000}
            disabled={mode === 'official'}
          />
          <button className="button primary" disabled={run.isPending || mode === 'official'}>
            Generar trayectoria
          </button>
        </form>
        <label className="checkbox">
          <input type="checkbox" checked={compare} onChange={(e) => setCompare(e.target.checked)} />{' '}
          Comparar políticas
        </label>
      </div>
      <Feedback pending={run.isPending} error={run.error} />
      {data && (data.semilla !== seed || data.configuracion.capitales[0] !== capital) && (
        <Notice>
          Parámetros editados. La trayectoria visible conserva semilla {data.semilla} y capital{' '}
          {fmt(data.configuracion.capitales[0])} USD; genera otra para aplicar los cambios.
        </Notice>
      )}
      <div className="simulation-grid">
        <Panel title="Terminal de reserva" label="U(t) / USD" className="trajectory-panel">
          {series ? (
            <>
              <div className="trajectory-status">
                <span>
                  {playing ? 'Reproduciendo' : 'En pausa'} · Evento {Math.min(index, max) + 1} /{' '}
                  {max + 1}
                </span>
                <span className={current?.tiempo_ruina != null ? 'ruin-flag' : 'technical'}>
                  {current?.tiempo_ruina != null
                    ? 'Ruina histórica registrada'
                    : 'Sin ruina observada hasta este evento'}
                </span>
              </div>
              <Chart
                title="Evolución de la reserva"
                xLabel="Tiempo (años)"
                yLabel="Reserva U(t) (USD)"
                height={presentation ? 280 : 440}
                data={traces}
                layout={{
                  xaxis: {
                    range: [0, data.horizonte],
                    title: { text: 'Tiempo (años)' },
                    gridcolor: '#3a3e41',
                  },
                  shapes: [
                    {
                      type: 'line',
                      xref: 'paper',
                      x0: 0,
                      x1: 1,
                      y0: 0,
                      y1: 0,
                      line: { color: colors.danger, dash: 'dash', width: 2 },
                    },
                    ...[1, 2, 3, 4].map((year) => ({
                      type: 'line' as const,
                      x0: year,
                      x1: year,
                      yref: 'paper' as const,
                      y0: 0,
                      y1: 1,
                      line: { color: '#646a6e', dash: 'dot' as const, width: 1 },
                    })),
                  ],
                  annotations:
                    current?.tiempo_ruina != null
                      ? [
                          {
                            x: current.tiempo_ruina,
                            y: 0,
                            text: 'Primera ruina',
                            font: { color: colors.danger },
                            showarrow: true,
                            arrowcolor: colors.danger,
                          },
                        ]
                      : [],
                }}
              />
              <div className="playback">
                <div className="button-row">
                  <button
                    className="icon-button"
                    aria-label="Evento anterior"
                    onClick={() => {
                      play(false);
                      seek(index - 1, max);
                    }}
                    disabled={index === 0}
                  >
                    <SkipBack aria-hidden="true" />
                  </button>
                  <button
                    className="button primary"
                    onClick={() => {
                      if (index >= max) seek(0, max);
                      play(!playing);
                    }}
                    disabled={!animations}
                  >
                    {playing ? (
                      <Pause size={18} aria-hidden="true" />
                    ) : (
                      <Play size={18} aria-hidden="true" />
                    )}
                    {playing ? 'Pausar' : 'Reproducir'}
                  </button>
                  <button
                    className="icon-button"
                    aria-label="Siguiente evento"
                    onClick={() => {
                      play(false);
                      seek(index + 1, max);
                    }}
                    disabled={index >= max}
                  >
                    <SkipForward aria-hidden="true" />
                  </button>
                  <button
                    className="icon-button"
                    aria-label="Reiniciar reproducción"
                    onClick={reset}
                  >
                    <RotateCcw aria-hidden="true" />
                  </button>
                </div>
                <label className="speed">
                  Velocidad
                  <select
                    aria-label="Velocidad de reproducción"
                    value={speed}
                    onChange={(e) => setSpeed(+e.target.value)}
                  >
                    {[0.5, 1, 2, 4].map((v) => (
                      <option key={v} value={v}>
                        {v}×
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              <label className="timeline">
                Línea temporal de eventos
                <input
                  type="range"
                  min={0}
                  max={max}
                  value={Math.min(index, max)}
                  onChange={(e) => {
                    play(false);
                    seek(+e.target.value, max);
                  }}
                />
              </label>
              <p className="panel-note">
                {data.resultados.emparejamiento} Los siniestros son saltos verticales; las líneas
                entre eventos representan primas a tasa constante.
              </p>
            </>
          ) : (
            <Empty>
              Genera una trayectoria para activar la terminal y reproducir eventos sin volver a
              simular.
            </Empty>
          )}
        </Panel>
        <Panel
          title="Telemetría"
          label={policy === 'fija' ? 'Prima fija' : 'Prima variable'}
          className="telemetry"
        >
          <label className="control">
            Política inspeccionada
            <select
              value={policy}
              onChange={(e) => setPolicy(e.target.value as 'fija' | 'variable')}
            >
              <option value="fija">Prima fija —</option>
              <option value="variable">Prima variable ┄</option>
            </select>
          </label>
          <Metric
            label="Reserva actual"
            value={current ? fmt(current.reserva) : '—'}
            unit="USD"
            tone={
              current && current.reserva < 0 ? 'danger' : policy === 'fija' ? 'fixed' : 'variable'
            }
          />
          <div className="telemetry-small">
            <Metric
              label="Tiempo transcurrido"
              value={current ? fmt(current.tiempo, 5) : '—'}
              unit="años"
            />
            <Metric
              label="Tasa vigente"
              value={current ? fmt(current.tasa_prima) : '—'}
              unit="USD/año"
            />
            <Metric label="Siniestros" value={current?.cantidad_siniestros ?? '—'} />
            <Metric
              label="Primas acumuladas"
              value={current ? fmt(current.primas_acumuladas) : '—'}
              unit="USD"
            />
            <Metric
              label="Reclamaciones acumuladas"
              value={current ? fmt(current.siniestros_acumulados) : '—'}
              unit="USD"
            />
            <Metric
              label="Capital mínimo"
              value={current ? fmt(current.capital_minimo) : '—'}
              unit="USD"
            />
          </div>
          <Metric
            label="Primera ruina observada"
            value={current ? fmt(current.tiempo_ruina, 6) : '—'}
            unit="años; condicional a su ocurrencia"
          />
        </Panel>
      </div>
      {selected && (
        <Panel
          title="Registro de eventos"
          label="Mismos datos que la reproducción"
          className="event-log"
        >
          <DataTable
            caption={`Historial ${policy}; se muestran hasta 30 eventos alrededor de la selección. Tabla completa en JSON.`}
            headers={[
              'Evento',
              'Tiempo (años)',
              'Tipo',
              'Monto (USD)',
              'Reserva antes (USD)',
              'Reserva después (USD)',
              'Tasa aplicada (USD/año)',
            ]}
            rows={selected.eventos
              .slice(Math.max(0, index - 10), Math.min(max + 1, Math.max(0, index - 10) + 30))
              .map((p, i) => [
                Math.max(0, index - 10) + i + 1,
                fmt(p.tiempo, 6),
                p.evento,
                fmt(p.monto),
                fmt(p.reserva_anterior),
                fmt(p.reserva),
                fmt(p.tasa_aplicada),
              ])}
          />
        </Panel>
      )}
      <Formula
        tex={String.raw`\tau=\inf\{t\geq0:U(t)<0\},\quad \text{ruina hasta }T:\ \tau\leq T`}
        explanation="El motor continúa hasta el horizonte. Volver a una reserva positiva no borra la primera ruina registrada."
      />
      <MetadataView data={data} />
    </>
  );
}
