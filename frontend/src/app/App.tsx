import { lazy, Suspense, useEffect, useState } from 'react';
import { NavLink, Route, Routes, useLocation, useNavigate, Link } from 'react-router-dom';
import { useQuery, skipToken } from '@tanstack/react-query';
import { MotionConfig, motion, useReducedMotion } from 'motion/react';
import { Maximize, Minimize, Settings2, Radio, SlidersHorizontal } from 'lucide-react';
import { api, type Metadata } from '../api/client';
import { useConfig, useSystem } from '../hooks/queries';
import { useLab, usePlayback } from '../stores/lab';
import { modules } from './modules';
import { Notice, Feedback } from '../components/ui';

const Overview = lazy(() => import('../features/Overview'));
const RandomEngine = lazy(() => import('../features/RandomEngine'));
const ProbabilityModels = lazy(() => import('../features/ProbabilityModels'));
const ActuarialModel = lazy(() => import('../features/ActuarialModel'));
const SimulationEngine = lazy(() => import('../features/SimulationEngine'));
const MonteCarlo = lazy(() =>
  import('../features/Experiments').then((m) => ({ default: m.MonteCarlo })),
);
const RiskAnalysis = lazy(() =>
  import('../features/Experiments').then((m) => ({ default: m.RiskAnalysis })),
);
const ScientificValidation = lazy(() => import('../features/ScientificValidation'));

export default function App() {
  const { mode, presentation, animations, set } = useLab();
  const reduced = useReducedMotion();
  const location = useLocation();
  const navigate = useNavigate();
  const active = Math.max(
    0,
    modules.findIndex((m) => m.path === location.pathname),
  );
  const module = modules[active];
  const health = useQuery({
    queryKey: ['health'],
    queryFn: api.health,
    refetchInterval: 15000,
    retry: 1,
  });
  const system = useSystem();
  const config = useConfig(mode);
  const metadata = useQuery<Metadata>({ queryKey: ['last-result'], queryFn: skipToken });
  const [fullscreenMessage, setFullscreenMessage] = useState('');

  useEffect(() => {
    document.title = `${module.name} · ACTUARIA LAB`;
  }, [module.name]);
  useEffect(() => {
    if (reduced) {
      set({ animations: false });
      usePlayback.getState().play(false);
    }
  }, [reduced, set]);
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (
        !presentation ||
        e.altKey ||
        e.ctrlKey ||
        e.metaKey ||
        (e.target instanceof Element &&
          e.target.closest('input,select,textarea,button,a,summary,[contenteditable]'))
      )
        return;
      if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
        e.preventDefault();
        navigate(modules[(active + (e.key === 'ArrowRight' ? 1 : 7)) % 8].path);
      }
      if (e.key === 'Escape') set({ presentation: false });
    }
    window.addEventListener('keydown', key);
    return () => window.removeEventListener('keydown', key);
  }, [presentation, active, navigate, set]);
  useEffect(() => {
    const sync = () => {
      if (!document.fullscreenElement) set({ presentation: false });
    };
    document.addEventListener('fullscreenchange', sync);
    return () => document.removeEventListener('fullscreenchange', sync);
  }, [set]);
  async function togglePresentation() {
    if (presentation) {
      set({ presentation: false });
      if (document.fullscreenElement) await document.exitFullscreen();
    } else {
      set({ presentation: true });
      try {
        await document.documentElement.requestFullscreen();
        setFullscreenMessage('');
      } catch {
        setFullscreenMessage(
          'El navegador no permitió pantalla completa. La composición de presentación sigue activa.',
        );
      }
    }
  }
  const components = [
    <Overview />,
    <RandomEngine />,
    <ProbabilityModels />,
    <ActuarialModel />,
    <SimulationEngine />,
    <MonteCarlo />,
    <RiskAnalysis />,
    <ScientificValidation />,
  ];
  return (
    <MotionConfig reducedMotion={animations ? 'user' : 'always'}>
      <div className={`app-shell ${presentation ? 'presentation' : ''} module-${active}`}>
        <a href="#main-content" className="skip-link">
          Saltar al laboratorio
        </a>
        <header className="app-header">
          <Link to="/laboratorio" className="brand" aria-label="ACTUARIA LAB, inicio">
            <svg viewBox="0 0 48 48" aria-hidden="true">
              <path d="M4 40L20 7h12l12 33H32L23 17 13 40Z" fill="currentColor" />
              <path d="M16 29h23v6H13Z" fill="#17191b" />
            </svg>
            <span>
              ACTUARIA<span className="brand-lab">LAB</span>
              <small>Solvency & Risk Simulation System</small>
            </span>
          </Link>
          <span className="version technical">
            v{health.data?.version ?? '0.1.0'}
            <br />
            Módulo {String(active).padStart(2, '0')}
          </span>
          <div className={`connection ${health.data ? 'connected' : 'disconnected'}`} role="status">
            <Radio size={16} aria-hidden="true" />
            {health.data
              ? 'API conectada'
              : health.isPending
                ? 'Conectando API'
                : 'API sin conexión'}
          </div>
          <label className="mode-control">
            <span className="sr-only">Modo de funcionamiento</span>
            <select
              aria-label="Modo de funcionamiento"
              value={mode}
              onChange={(e) => {
                set({ mode: e.target.value as 'dev' | 'official' });
                usePlayback.getState().play(false);
              }}
            >
              <option value="dev">Modo didáctico</option>
              <option value="official">Modo científico</option>
            </select>
          </label>
          <button
            className="presentation-toggle button secondary"
            onClick={() => void togglePresentation()}
            aria-pressed={presentation}
          >
            {presentation ? (
              <Minimize size={17} aria-hidden="true" />
            ) : (
              <Maximize size={17} aria-hidden="true" />
            )}
            <span>{presentation ? 'Salir' : 'Presentación'}</span>
          </button>
          <details className="settings">
            <summary aria-label="Abrir configuración">
              <Settings2 size={20} aria-hidden="true" />
            </summary>
            <div className="settings-popover">
              <h2>Configuración</h2>
              <label className="checkbox">
                <input
                  type="checkbox"
                  checked={animations}
                  disabled={!!reduced}
                  onChange={(e) => {
                    set({ animations: e.target.checked });
                    if (!e.target.checked) usePlayback.getState().play(false);
                  }}
                />{' '}
                Animaciones informativas
              </label>
              {reduced && <p>Movimiento reducido del sistema activo.</p>}
              <p>
                En presentación, usa ← / → fuera de los controles para cambiar de módulo. Escape
                sale de pantalla completa.
              </p>
              <details>
                <summary>Configuración {mode === 'dev' ? 'de desarrollo' : 'oficial'}</summary>
                <pre>{JSON.stringify(config.data, null, 2)}</pre>
              </details>
            </div>
          </details>
        </header>
        <nav className="module-navigation" aria-label="Módulos del laboratorio">
          {modules.map((m, i) => (
            <NavLink to={m.path} end={i === 0} key={m.path}>
              <span className="nav-number">{String(i).padStart(2, '0')}</span>
              <span>{m.name}</span>
            </NavLink>
          ))}
        </nav>
        <main id="main-content" tabIndex={-1}>
          <div className="module-heading">
            <div>
              <div className="module-kicker">
                <span>
                  {String(active).padStart(2, '0')} / {module.name}
                </span>
                <span className="mode-badge">
                  {mode === 'dev' ? 'Exploración didáctica' : 'Consulta científica'}
                </span>
              </div>
              <h1>{module.title}</h1>
              <p>{module.subtitle}</p>
            </div>
            <div className="heading-mark" aria-hidden="true">
              <SlidersHorizontal />
              <span>ACT / {String(active).padStart(2, '0')}</span>
              <div className="checker" />
            </div>
          </div>
          {!health.data && health.error && (
            <Notice error>
              No hay conexión con la API. Inicia el backend en el puerto 8000 y vuelve a intentar la
              operación.
            </Notice>
          )}
          {mode === 'official' && (
            <Notice>
              Modo científico: parámetros protegidos,{' '}
              {config.data?.replicas.toLocaleString('es-CO') ?? '50.000'} réplicas por escenario.
              Consulta los resultados guardados en Riesgo. Una demostración previa conserva su
              clasificación didáctica; no se convierte en oficial.
            </Notice>
          )}
          {fullscreenMessage && <Notice>{fullscreenMessage}</Notice>}
          <Suspense fallback={<Feedback pending error={null} />}>
            <motion.div
              key={location.pathname}
              initial={animations ? { opacity: 0 } : false}
              animate={{ opacity: 1 }}
              transition={{ duration: 0.16 }}
            >
              <Routes>
                {/* Rutas relativas a /laboratorio/* (ver app/Root.tsx). */}
                {modules.map((m, i) =>
                  i === 0 ? (
                    <Route index key={m.path} element={components[i]} />
                  ) : (
                    <Route
                      path={m.path.slice('/laboratorio/'.length)}
                      key={m.path}
                      element={components[i]}
                    />
                  ),
                )}
                <Route
                  path="*"
                  element={
                    <Notice>
                      El módulo no existe. <Link to="/laboratorio">Volver al sistema</Link>
                    </Notice>
                  }
                />
              </Routes>
            </motion.div>
          </Suspense>
        </main>
        <footer className="status-bar">
          <span>
            <b>ACTUARIA LAB</b> / Laboratorio científico
          </span>
          {metadata.data ? (
            <>
              <span>Última ejecución: {metadata.data.clasificacion}</span>
              <span>Semilla {metadata.data.semilla}</span>
              <span>
                N={metadata.data.replicas} · T={metadata.data.horizonte} años
              </span>
              <span>{metadata.data.procedencia}</span>
            </>
          ) : (
            <span>
              Sin ejecución interactiva · configuración {mode === 'dev' ? 'dev' : 'oficial'}
            </span>
          )}
          <span className="commit">
            Git {system.data?.commit?.slice(0, 7) ?? 'no disponible'}
            {system.data?.cambios_locales ? ' + cambios locales' : ''}
          </span>
        </footer>
      </div>
    </MotionConfig>
  );
}
