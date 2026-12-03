import { Link } from 'react-router-dom';
import { Activity, Cpu, FlaskConical, ShieldCheck } from 'lucide-react';
import { useConfig, useSystem } from '../hooks/queries';
import { useLab } from '../stores/lab';
import { Metric, Panel, Notice, percent } from '../components/ui';

const nodes = [
  ['LCG', 'Semilla y recurrencia', '/random-engine', 30, 35],
  ['Uniformes', 'Valores en (0, 1)', '/random-engine', 260, 35],
  ['Exponencial', 'Tiempo entre eventos', '/probability-models', 490, 35],
  ['Gamma', 'Monto del siniestro', '/probability-models', 490, 150],
  ['Cramér–Lundberg', 'Reserva y políticas', '/actuarial-model', 260, 150],
  ['Simulación', 'Trayectoria U(t)', '/simulation-engine', 30, 150],
  ['Monte Carlo', 'Réplicas y estimación', '/monte-carlo', 30, 265],
  ['Análisis', 'Riesgo e incertidumbre', '/risk-analysis', 260, 265],
  ['Capital óptimo', 'Decisión en la malla', '/risk-analysis', 490, 265],
] as const;

export default function Overview() {
  const mode = useLab((s) => s.mode);
  const config = useConfig(mode);
  const system = useSystem();
  const c = config.data;
  return (
    <>
      <div className="overview-grid">
        <section className="research-intro">
          <div className="large-symbol" aria-hidden="true">
            U(t)
          </div>
          <h2>
            El riesgo se comprende
            <br />
            cuando se puede explorar.
          </h2>
          <p>
            ¿Cómo cambia la probabilidad de ruina de una aseguradora de automóviles al variar el
            capital inicial y su política de primas?
          </p>
          <Link to="/simulation-engine" className="button primary">
            <Activity size={19} aria-hidden="true" /> Abrir la simulación
          </Link>
          <span className="technical intro-note">
            Modelo sintético · Horizonte finito · Código reproducible
          </span>
        </section>
        <Panel title="Del número al riesgo" label="Mapa del modelo" className="pipeline-panel">
          <p className="panel-note">Selecciona una etapa para entrar en su laboratorio.</p>
          <svg
            className="pipeline"
            viewBox="0 0 720 370"
            role="group"
            aria-label="Flujo científico interactivo"
          >
            <defs>
              <marker
                id="flow-cyan"
                viewBox="0 0 8 8"
                refX="7"
                refY="4"
                markerWidth="5"
                markerHeight="5"
                orient="auto"
              >
                <path d="M0 0L8 4L0 8Z" fill="var(--accent-cyan)" />
              </marker>
              <marker
                id="flow-lime"
                viewBox="0 0 8 8"
                refX="7"
                refY="4"
                markerWidth="5"
                markerHeight="5"
                orient="auto"
              >
                <path d="M0 0L8 4L0 8Z" fill="var(--accent-lime)" />
              </marker>
              <pattern id="dots" width="20" height="20" patternUnits="userSpaceOnUse">
                <circle cx="1" cy="1" r="1" fill="#50575a" />
              </pattern>
            </defs>
            <rect width="720" height="370" fill="url(#dots)" />
            {[
              ['LCG', 'Uniformes', 'M210 72H260'],
              ['Uniformes', 'Exponencial', 'M440 72H490'],
              ['Exponencial', 'Cramér–Lundberg', 'M560 111V124H300V150'],
              ['Gamma', 'Cramér–Lundberg', 'M490 187H440'],
              ['Cramér–Lundberg', 'Simulación', 'M260 187H210'],
              ['Simulación', 'Monte Carlo', 'M120 226V265'],
              ['Monte Carlo', 'Análisis', 'M210 302H260'],
              ['Análisis', 'Capital óptimo', 'M440 302H490'],
            ].map(([from, to, d]) => (
              <path
                key={`${from}-${to}`}
                d={d}
                data-from={from}
                data-to={to}
                className="pipeline-wire"
                markerEnd="url(#flow-cyan)"
              >
                <title>
                  {from} alimenta {to}
                </title>
              </path>
            ))}
            <path
              d="M400 111V136H580V150"
              stroke="var(--background-secondary)"
              strokeWidth="7"
              fill="none"
              aria-hidden="true"
            />
            <path
              d="M400 111V136H580V150"
              data-from="Uniformes"
              data-to="Gamma"
              className="pipeline-wire secondary-wire"
              markerEnd="url(#flow-lime)"
            >
              <title>Uniformes alimenta Gamma</title>
            </path>
            {nodes.map(([name, detail, path, x, y], i) => (
              <Link key={name} to={path} aria-label={`Explorar ${name}`}>
                <g className={`pipeline-node node-${i}`} transform={`translate(${x} ${y})`}>
                  <rect width="180" height="76" rx="4" />
                  <text x="12" y="30" className="node-title">
                    {name}
                  </text>
                  <text x="12" y="54" className="node-detail">
                    {detail}
                  </text>
                </g>
              </Link>
            ))}
          </svg>
          <div className="pipeline-legend">
            <span>
              <i className="swatch policy-fixed" /> Interacción y prima fija
            </span>
            <span>
              <i className="swatch policy-variable" /> Prima variable
            </span>
          </div>
        </Panel>
        <section className="research-brief">
          <span className="technical">Pregunta de investigación</span>
          <h2>
            Dos políticas.
            <br />
            Un mismo proceso de siniestros.
          </h2>
          <p>
            Estimar la probabilidad de primera ruina hasta T y localizar el menor capital evaluado
            que satisface el umbral de riesgo.
          </p>
          <div className="policy-tags">
            <span className="policy-fixed">— Prima fija</span>
            <span className="policy-variable">┄ Prima variable</span>
          </div>
        </section>
        <section className="overview-numbers">
          <Metric label="Horizonte temporal" value={c?.horizonte_anios ?? '—'} unit="años" />
          <Metric
            label="Réplicas por escenario"
            value={c?.replicas.toLocaleString('es-CO') ?? '—'}
            unit={mode === 'official' ? 'configuración oficial' : 'configuración de desarrollo'}
          />
          <Metric
            label="Umbral de ruina"
            value={c ? percent(c.umbral_ruina) : '—'}
            unit="probabilidad hasta T"
          />
        </section>
      </div>
      <div className="capabilities-row">
        <Panel title="Motor científico" label="Python">
          <div className="icon-heading">
            <Cpu aria-hidden="true" />
            <p>LCG propio, transformada inversa, aceptación–rechazo y simulación por eventos.</p>
          </div>
        </Panel>
        <Panel title="Evidencia disponible" label="Estado real">
          <div className="icon-heading">
            <ShieldCheck aria-hidden="true" />
            <p>
              {system.data?.capacidades.find((v) => v.nombre === 'Resultados oficiales')?.estado ===
              'disponible'
                ? 'Existen archivos marcados como oficiales. Consulta su configuración y procedencia.'
                : 'Pilotos disponibles. Resultados oficiales finales pendientes.'}
            </p>
          </div>
        </Panel>
        <Panel title="Exploración reproducible" label="Sin servicios externos">
          <div className="icon-heading">
            <FlaskConical aria-hidden="true" />
            <p>
              Semillas explícitas y datos trazables. Las demostraciones se distinguen de las
              corridas oficiales.
            </p>
          </div>
        </Panel>
      </div>
      <Notice>
        El capital conservador y la ratificación de parámetros A/B siguen pendientes. Los pilotos no
        certifican resultados oficiales.
      </Notice>
      {config.error && <Notice error>{config.error.message}</Notice>}
    </>
  );
}
