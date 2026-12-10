import { useEffect, useReducer, useState } from 'react';
import { useReducedMotion } from 'motion/react';
import { ApiError, type Schema, type StorySweep } from '../../api/client';
import { PlaybackBar, type Speed } from './PlaybackBar';
import { ScenarioBand } from './ScenarioBand';
import { StoryLayout } from './StoryLayout';
import { useStoryFutures, useStorySweep } from './useStoryData';
import { useStoryScenario } from './useStoryScenario';
import type { Prima, Scenario } from './scenario';
import { Fan } from './fija-o-variable/Fan';
import { PremiumChart } from './fija-o-variable/PremiumChart';
import {
  FAN_REPLICAS,
  HIGHLIGHT,
  POLITICAS,
  gridIndex,
  money,
  percent,
  policyView,
  ruinedAmongFirst,
  ruinedBy,
  year,
  type PolicyView,
} from './fija-o-variable/model';
import '../../styles/historia-fija-o-variable.css';

const SCENE_LABEL = 'Las dos primas con los mismos choques';
const PLAY_LABEL = '▶ Simular las dos';
const PREV_ARIA = 'Paso anterior: medio año o un capital';
const NEXT_ARIA = 'Paso siguiente: medio año o un capital';
const YEAR_SECONDS = 1.2;
/** Futuros revisados por cuadro en la búsqueda del capital, según la velocidad. */
const CHUNK: Record<Speed, number> = { 1: 10, 2: 25, 4: 60 };
const NAME: Record<Prima, string> = { fija: 'Fija', variable: 'Variable' };
const EPS = 1e-9;

const errorText = (error: unknown) =>
  `No se pudo simular: ${error instanceof ApiError ? error.message : 'el motor no respondió.'}`;

/**
 * Paso 4. Las dos primas con los mismos futuros del motor. La reproducción tiene dos tramos:
 * p de 0 a 2·horizonte recorre los años en medios años; después, un paso por capital probado.
 */
export default function FijaOVariable() {
  const { scenario, save } = useStoryScenario();
  const sweep = useStorySweep();
  const index = sweep.data ? gridIndex(sweep.data.resultados.capitales, scenario.capital) : null;
  return (
    <StoryLayout
      step={3}
      title="¿Qué forma de cobrar necesita menos capital?"
      subtitle="Las dos primas con los mismos choques: así se ve por qué una aguanta más."
    >
      <ScenarioBand scenario={scenario} onSave={save}
        primaMode="readonly"
        primaReadonlyText="las dos, comparadas" />
      {sweep.data && index !== null ? (
        <Comparison
          key={sweep.data.resultados.capitales[index]}
          sweep={sweep.data}
          index={index}
          scenario={scenario}
        />
      ) : (
        <>
          <section className="scene fov" aria-label={SCENE_LABEL}>
            {sweep.isError ? (
              <p className="fov-state err" role="alert">
                {errorText(sweep.error)}
              </p>
            ) : (
              <p className="fov-state" role="status">
                Simulando los mismos futuros con las dos primas…
              </p>
            )}
          </section>
          <WaitingBar />
        </>
      )}
    </StoryLayout>
  );
}

/** Sin datos del motor todavía: la barra se ve pero no responde. */
function WaitingBar() {
  const none = () => undefined;
  return (
    <PlaybackBar
      disabled
      playing={false}
      playLabel={PLAY_LABEL}
      onTogglePlay={none}
      onRestart={none}
      onPrev={none}
      onNext={none}
      onEnd={none}
      prevLabel="‹ Paso"
      nextLabel="Paso ›"
      prevAriaLabel={PREV_ARIA}
      nextAriaLabel={NEXT_ARIA}
      speed={1}
      onSpeedChange={none}
      progress={0}
      progressLabel=""
      atStart
      atEnd
    />
  );
}

interface Play {
  p: number;
  playing: boolean;
}

type PlayAction =
  | { type: 'toggle' }
  | { type: 'restart' }
  | { type: 'prev' }
  | { type: 'next' }
  | { type: 'end' }
  | { type: 'tick'; dt: number; speed: Speed };

function playReducer(half: number, end: number, futures: number) {
  return (s: Play, a: PlayAction): Play => {
    switch (a.type) {
      case 'toggle':
        if (s.playing) return { ...s, playing: false };
        return { p: s.p >= end - EPS ? 0 : s.p, playing: true };
      case 'restart':
        return { p: 0, playing: false };
      case 'prev':
        return { p: Math.max(0, Math.ceil(s.p - EPS) - 1), playing: false };
      case 'next':
        return { p: Math.min(end, Math.floor(s.p + EPS) + 1), playing: false };
      case 'end':
        return { p: end, playing: false };
      case 'tick': {
        const p =
          s.p < half
            ? Math.min(half, s.p + ((a.dt * a.speed) / YEAR_SECONDS) * 2)
            : Math.min(end, s.p + CHUNK[a.speed] / futures);
        return { p, playing: p < end };
      }
    }
  };
}

interface ComparisonProps {
  sweep: StorySweep;
  index: number;
  scenario: Scenario;
}

function Comparison({ sweep, index, scenario }: ComparisonProps) {
  const res = sweep.resultados;
  const horizon = sweep.horizonte;
  const half = horizon * 2;
  const grid = res.capitales[index];
  const views = POLITICAS.flatMap((p) => {
    const v = policyView(res, p, index);
    return v ? [v] : [];
  });
  const total = sweep.replicas ?? views[0]?.point.futuros.length ?? 0;
  const last = Math.max(...views.map((v) => v.optimoIndex ?? res.capitales.length - 1));
  const end = half + last + 1;

  const reduced = !!useReducedMotion();
  const [speed, setSpeed] = useState<Speed>(1);
  const [play, dispatch] = useReducer(playReducer(half, end, Math.max(1, total)), {
    p: reduced ? end : 0,
    playing: false,
  });
  useEffect(() => {
    if (!play.playing) return;
    let before = performance.now();
    let id = requestAnimationFrame(function frame(now) {
      const dt = Math.max(0, Math.min(0.1, (now - before) / 1000));
      before = now;
      dispatch({ type: 'tick', dt, speed });
      id = requestAnimationFrame(frame);
    });
    return () => cancelAnimationFrame(id);
  }, [play.playing, speed]);

  const futures = useStoryFutures(grid, POLITICAS, FAN_REPLICAS);
  const drawn = futures.data?.resultados.futuros ?? [];

  const p = play.p;
  const t = Math.min(horizon, p / 2);
  const q = Math.max(0, p - half);
  const full = Math.floor(q + EPS);
  const frac = q - full;
  const done = p >= end - EPS;
  const yearsDone = t >= horizon - EPS;

  const highlighted = Object.fromEntries(
    drawn.filter((f) => f.replica === HIGHLIGHT).map((f) => [f.politica, f]),
  ) as Partial<Record<Prima, Schema['FuturoHistoria']>>;
  const reserves = drawn.flatMap((f) => f.eventos.map((e) => Math.max(e.reserva, e.reserva_anterior)));
  const yMax = Math.max(200000, Math.ceil(Math.max(0, ...reserves) / 100000) * 100000);

  const say = (f?: Schema['FuturoHistoria']) =>
    !f
      ? '…'
      : f.tiempo_ruina !== null
        ? `quiebra en el año ${year(Math.round(f.tiempo_ruina * 10) / 10)}`
        : `aguanta los ${horizon} años`;

  const fija = views.find((v) => v.politica === 'fija');
  const variable = views.find((v) => v.politica === 'variable');
  // Futuros que quiebran con una prima y no con la otra: réplica k es el mismo futuro en las dos.
  const onlyIn = (a?: PolicyView, b?: PolicyView) =>
    a && b ? a.point.futuros.filter((f, k) => f.ruina && !b.point.futuros[k]?.ruina).length : 0;

  const result = (v: PolicyView) => {
    const known = v.optimoIndex !== null ? q >= v.optimoIndex + 1 - EPS : q >= res.capitales.length - EPS;
    if (known)
      return v.optimo !== null ? (
        <p>
          Necesita <b className={v.politica}>{money(v.optimo)}</b>
          {v.primaMedia !== null && <> · cobra {money(v.primaMedia)}/año</>}
        </p>
      ) : (
        <p>
          Necesita <b className={v.politica}>más de {money(res.capitales[res.capitales.length - 1])}</b>
        </p>
      );
    if (p <= half + EPS) return null;
    const partial = frac > 1e-6;
    const i = Math.min(res.capitales.length - 1, full);
    const idx = partial ? i : Math.max(0, i - 1);
    const n = partial ? Math.round(frac * total) : total;
    const point = v.capitales[idx];
    const k = partial ? ruinedAmongFirst(point.futuros, n) : point.ruinas;
    return (
      <p className="running">
        Probando {money(point.capital)}: {k} de {n} quiebran
      </p>
    );
  };

  let verdict: string;
  let costly: string | null = null;
  let tail = '';
  if (!done) verdict = p > 0 ? 'Al terminar: capital y costo de cada una.' : 'Pulsa «Simular las dos» para comparar.';
  else if (fija?.optimo != null && variable?.optimo != null) {
    const dc = fija.optimo - variable.optimo;
    const [less, other] = dc >= 0 ? [variable, fija] : [fija, variable];
    verdict =
      dc === 0
        ? 'Las dos necesitan el mismo capital'
        : `La ${less.politica} necesita ${money(Math.abs(dc))} menos de capital`;
    if (less.primaMedia !== null && other.primaMedia !== null) {
      const dp = less.primaMedia - other.primaMedia;
      verdict += ', pero cobra ';
      costly = `${money(Math.abs(dp))} ${dp >= 0 ? 'más' : 'menos'}`;
      tail = ' por año.';
    } else verdict += '.';
  } else
    verdict = `Una de las primas no llega a la meta con ${money(res.capitales[res.capitales.length - 1])} o menos.`;

  const progressLabel =
    p <= half + EPS
      ? `Año ${year(Math.round(t * 10) / 10)} de ${horizon}`
      : done
        ? 'Listo'
        : `Capital ${Math.min(res.capitales.length, full + (frac > 1e-6 ? 1 : 0))} de ${end - half}`;

  return (
    <>
      <section className="scene fov" aria-label={SCENE_LABEL}>
        {views.map((v) => (
          <section
            key={v.politica}
            className={`fov-panel${scenario.prima === v.politica ? ' is-scenario' : ''}`}
            aria-label={`Prima ${v.politica}`}
          >
            <div className="panel-head">
              <h2>
                {NAME[v.politica]}
                {scenario.prima === v.politica && <span className="fov-tag">tu escenario</span>}
              </h2>
              <span className="count">
                {yearsDone ? v.point.ruinas : ruinedBy(v.point.futuros, t)} de {total} quiebran
              </span>
            </div>
            {futures.isSuccess ? (
              <Fan
                futures={drawn.filter((f) => f.politica === v.politica)}
                highlight={HIGHLIGHT}
                horizon={horizon}
                t={t}
                yMin={-20000}
                yMax={yMax}
                label={`Abanico con prima ${v.politica}: ${FAN_REPLICAS.length} de los mismos ${total} futuros.`}
              />
            ) : (
              <p className="fov-state">{futures.isError ? '—' : 'Trayendo los futuros del motor…'}</p>
            )}
            {yearsDone && (
              <p className="fov-psi">
                Probabilidad de quebrar: {percent(v.point.probabilidad_ruina)} (entre{' '}
                {percent(v.point.ic_inferior)} y {percent(v.point.ic_superior)})
              </p>
            )}
          </section>
        ))}
        <div className="fov-panel">
          <div className="panel-head">
            <h2>Prima de cada año</h2>
            <span className="key">
              <i className="fija" />
              fija
              <i className="variable" />
              variable
            </span>
          </div>
          {futures.isSuccess ? (
            <PremiumChart futures={highlighted} number={HIGHLIGHT + 1} horizon={horizon} t={t} />
          ) : (
            <p className="fov-state">{futures.isError ? '—' : 'Trayendo los futuros del motor…'}</p>
          )}
        </div>
        <p className="caption">
          Las dos primas viven los mismos {total} futuros, con los mismos choques. Se dibujan{' '}
          {FAN_REPLICAS.length}, empezando con {money(grid)}. En negro, el nº {HIGHLIGHT + 1}: con fija{' '}
          {say(highlighted.fija)}; con variable {say(highlighted.variable)}.
          {scenario.capital !== grid && (
            <>
              {' '}
              Tus {money(scenario.capital)} no están entre los montos probados: se usan los futuros de{' '}
              {money(grid)}, el más cercano por debajo.
            </>
          )}
          {yearsDone && (
            <>
              {' '}
              Con {money(grid)}, {onlyIn(fija, variable)} futuros quiebran sólo con fija y{' '}
              {onlyIn(variable, fija)} sólo con variable.
            </>
          )}
        </p>
        {futures.isError && (
          <p className="fov-state err caption" role="alert">
            {errorText(futures.error)}
          </p>
        )}
        {views.map((v) => (
          <div key={v.politica} className="result" data-testid={`resultado-${v.politica}`}>
            {result(v)}
          </div>
        ))}
        <div className="result" role="status">
          <p className="verdict">
            {verdict}
            {costly && <b>{costly}</b>}
            {tail}
          </p>
        </div>
      </section>
      <PlaybackBar
        playing={play.playing}
        playLabel={done ? '↺ Simular otra vez' : p > 0 ? '▶ Continuar' : PLAY_LABEL}
        onTogglePlay={() => dispatch({ type: 'toggle' })}
        onRestart={() => dispatch({ type: 'restart' })}
        onPrev={() => dispatch({ type: 'prev' })}
        onNext={() => dispatch({ type: 'next' })}
        onEnd={() => dispatch({ type: 'end' })}
        prevLabel="‹ Paso"
        nextLabel="Paso ›"
        prevAriaLabel={PREV_ARIA}
        nextAriaLabel={NEXT_ARIA}
        speed={speed}
        onSpeedChange={setSpeed}
        progress={p / end}
        progressLabel={progressLabel}
        atStart={p <= 0}
        atEnd={done}
      />
    </>
  );
}
