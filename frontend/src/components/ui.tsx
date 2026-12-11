import { useId, type ReactNode } from 'react';
import katex from 'katex';
import { AlertTriangle, LoaderCircle, Database, Download } from 'lucide-react';
import type { Metadata } from '../api/client';

export const fmt = (value: number | null | undefined, digits = 2) =>
  value === null
    ? 'No observado'
    : value === undefined
      ? 'No disponible'
      : new Intl.NumberFormat('es-CO', { maximumFractionDigits: digits }).format(value);
export const percent = (value: number) => `${fmt(value * 100, 3)} %`;

export function Panel({
  title,
  label,
  className = '',
  children,
}: {
  title: string;
  label?: string;
  className?: string;
  children: ReactNode;
}) {
  return (
    <section className={`panel ${className}`}>
      <header className="panel-heading">
        <h2>{title}</h2>
        {label && <span className="technical">{label}</span>}
      </header>
      {children}
    </section>
  );
}
export function Metric({
  label,
  value,
  unit,
  tone = '',
}: {
  label: string;
  value: ReactNode;
  unit?: string;
  tone?: string;
}) {
  return (
    <div className={`metric ${tone ? `tone-${tone}` : ''}`}>
      <span>{label}</span>
      <strong>{value}</strong>
      {unit && <small>{unit}</small>}
    </div>
  );
}
export function Formula({ tex, explanation }: { tex: string; explanation: string }) {
  return (
    <div className="formula">
      <div
        dangerouslySetInnerHTML={{
          __html: katex.renderToString(tex, {
            throwOnError: false,
            output: 'htmlAndMathml',
            displayMode: true,
          }),
        }}
      />
      <p>{explanation}</p>
    </div>
  );
}
export function NumberControl({
  label,
  value,
  onChange,
  min,
  max,
  step = 1,
  unit,
  disabled,
}: {
  label: string;
  value: number;
  onChange: (v: number) => void;
  min: number;
  max: number;
  step?: number;
  unit?: string;
  disabled?: boolean;
}) {
  const id = useId();
  return (
    <label className="control" htmlFor={id}>
      <span>
        {label} {unit && <small>({unit})</small>}
      </span>
      <input
        id={id}
        type="number"
        required
        value={Number.isFinite(value) ? value : ''}
        min={min}
        max={max}
        step={step}
        disabled={disabled}
        onChange={(e) => onChange(e.currentTarget.valueAsNumber)}
      />
    </label>
  );
}
export function Notice({ children, error = false }: { children: ReactNode; error?: boolean }) {
  return (
    <div className={`notice ${error ? 'danger' : ''}`} role={error ? 'alert' : 'status'}>
      <AlertTriangle size={18} aria-hidden="true" />
      <div>{children}</div>
    </div>
  );
}
export function Feedback({ pending, error }: { pending: boolean; error: Error | null }) {
  return (
    <>
      {pending && (
        <p role="status" className="loading">
          <LoaderCircle size={18} aria-hidden="true" /> Ejecutando el motor científico…
        </p>
      )}
      {error && <Notice error>{error.message}</Notice>}
    </>
  );
}
export function Empty({
  children = 'Ajusta los parámetros y ejecuta el experimento para explorar datos del motor Python.',
}: {
  children?: ReactNode;
}) {
  return (
    <div className="empty">
      <Database aria-hidden="true" size={32} />
      <h3>Laboratorio preparado</h3>
      <p>{children}</p>
    </div>
  );
}
export function DataTable({
  headers,
  rows,
  caption,
}: {
  headers: string[];
  rows: ReactNode[][];
  caption: string;
}) {
  return (
    <div className="table-wrap" role="region" aria-label={caption} tabIndex={0}>
      <table>
        <caption>{caption}</caption>
        <thead>
          <tr>
            {headers.map((h) => (
              <th key={h} scope="col">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              {row.map((cell, j) => (
                <td key={j}>{cell}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
export function MetadataView({ data }: { data?: Metadata }) {
  if (!data) return null;
  return (
    <details className="metadata">
      <summary>Procedencia y límites del experimento · {data.clasificacion}</summary>
      <dl>
        <dt>Identificador</dt>
        <dd>{data.id}</dd>
        <dt>Procedencia</dt>
        <dd>{data.procedencia}</dd>
        <dt>Semilla / réplicas / horizonte</dt>
        <dd>
          {data.semilla} / {data.replicas} / {data.horizonte} años
        </dd>
        <dt>Commit</dt>
        <dd>
          {data.commit ?? 'No disponible'}
          {data.cambios_locales ? ' · árbol con cambios locales' : ''}
        </dd>
        <dt>Fecha UTC</dt>
        <dd>{data.fecha ?? 'No disponible'}</dd>
      </dl>
      <ul>
        {data.advertencias.map((a) => (
          <li key={a}>{a}</li>
        ))}
      </ul>
      <details>
        <summary>Configuración utilizada</summary>
        <pre>{JSON.stringify(data.configuracion, null, 2)}</pre>
      </details>
      <button
        className="button secondary"
        onClick={() => {
          const url = URL.createObjectURL(
            new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }),
          );
          const a = document.createElement('a');
          a.href = url;
          a.download = `actuaria-${data.id}.json`;
          a.click();
          URL.revokeObjectURL(url);
        }}
      >
        <Download size={16} aria-hidden="true" /> Exportar JSON
      </button>
    </details>
  );
}
