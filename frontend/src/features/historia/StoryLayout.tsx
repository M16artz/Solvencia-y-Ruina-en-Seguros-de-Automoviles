import { useEffect, type ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { useStoryScenario } from './useStoryScenario';

export const STEPS = [
  { path: '/', label: 'Un futuro posible' },
  { path: '/500-futuros', label: '500 futuros' },
  { path: '/cuanto-capital', label: '¿Cuánto capital?' },
  { path: '/fija-o-variable', label: '¿Fija o variable?' },
] as const;

export interface StoryLayoutProps {
  /** Índice del paso actual, 0 a 3. */
  step: number;
  title: string;
  subtitle: string;
  children: ReactNode;
}

/** Diseño editorial claro de la historia: anterior · pasos · siguiente, pregunta y escena. */
export function StoryLayout({ step, title, subtitle, children }: StoryLayoutProps) {
  const { query } = useStoryScenario();
  const prev = STEPS[step - 1];
  const next = STEPS[step + 1];
  useEffect(() => {
    document.title = `${STEPS[step].label} · Historia guiada`;
  }, [step]);
  return (
    <div className="historia">
      <header>
        {prev ? (
          <Link className="btn" to={prev.path + query} aria-label={`Anterior: ${prev.label}`}>
            ← Anterior
          </Link>
        ) : (
          <button type="button" className="btn" disabled title="Esta es la primera sección">
            ← Anterior
          </button>
        )}
        <nav aria-label="Secciones de la historia">
          <ol className="stepper">
            {STEPS.map((s, i) => (
              <li key={s.path}>
                <Link to={s.path + query} aria-current={i === step ? 'step' : undefined}>
                  <span className="n" aria-hidden="true">
                    {i + 1}
                  </span>
                  <span>
                    <span className="sr-only">Sección {i + 1} de 4: </span>
                    {s.label}
                  </span>
                </Link>
              </li>
            ))}
          </ol>
        </nav>
        {next ? (
          <Link className="btn dark" to={next.path + query} aria-label={`Siguiente: ${next.label}`}>
            Siguiente →
          </Link>
        ) : (
          <Link className="btn dark" to={STEPS[0].path + query}>
            ↺ Volver al inicio
          </Link>
        )}
      </header>
      <main id="contenido">
        <div className="question">
          <h1>{title}</h1>
          <p className="why">{subtitle}</p>
        </div>
        {children}
      </main>
      <footer className="historia-footer">
        <Link to="/laboratorio">Laboratorio técnico</Link>
      </footer>
    </div>
  );
}
