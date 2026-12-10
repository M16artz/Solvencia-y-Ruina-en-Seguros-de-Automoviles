import { PlaybackBar } from '../PlaybackBar';
import { formatThousands } from '../scenario';
import { dec1, ruinedBy, type FuturesView } from './data';
import { useTimeCursor } from './useTimeCursor';
import { WhenChart } from './WhenChart';

export interface FuturesSceneProps {
  view: FuturesView;
  /** Capital escrito en el escenario; si no está en la grilla se avisa cuál se muestra. */
  capital: number;
  reduced: boolean;
}

/** Quiebras tempranas: las que pasan en los primeros años, para el texto final. */
const EARLY_YEARS = 2;

/** Mosaico de futuros y "¿Cuándo quiebran?", recorridos con la barra de reproducción. */
export function FuturesScene({ view, capital, reduced }: FuturesSceneProps) {
  const { ruinTimes, horizonte } = view;
  const cursor = useTimeCursor(horizonte, reduced);
  const { t, atEnd } = cursor;
  const n = ruinTimes.length;
  const ruinedNow = ruinTimes.filter((r) => ruinedBy(r, t)).length;
  // Al final, la cuenta y el porcentaje son los del motor.
  const ruined = atEnd ? view.ruinas : ruinedNow;
  const share = atEnd ? view.probabilidad : n ? ruinedNow / n : 0;
  const ok = share <= view.umbral;
  const goal = Math.round(view.umbral * 1000) / 10;
  const goalText = `${String(goal).replace('.', ',')} % o menos`;
  const pct = `${dec1(share * 100)} %`;
  const allRuined = ruinTimes.filter((r) => r !== null) as number[];
  const early = allRuined.filter((r) => r < EARLY_YEARS).length;

  let caption = 'Cada escalón es una aseguradora que quiebra.';
  if (atEnd && allRuined.length === 0)
    caption = `Ninguna de las ${n} quiebra en estos ${horizonte} años.`;
  else if (atEnd)
    caption =
      (early / allRuined.length >= 0.5
        ? 'La mayoría quiebra temprano: '
        : 'Las quiebras se reparten en el tiempo: ') +
      `${Math.round((early / allRuined.length) * 10)} de cada 10 quiebras pasan en los primeros ${EARLY_YEARS} años.`;

  return (
    <>
      <section className="scene futuros-scene" aria-labelledby="futuros-title">
        <div className="mosaic-col">
          <div className="mosaic" aria-hidden="true">
            {ruinTimes.map((r, i) => (
              <i key={i} className={ruinedBy(r, t) ? 'r' : undefined} />
            ))}
          </div>
          <p className="legend">
            <span>
              <i />
              Sigue en pie
            </span>
            <span>
              <i className="r" />
              Quebró
            </span>
          </p>
        </div>
        <div className="side">
          <h2 id="futuros-title" className="sr-only">
            Cuántas aseguradoras quiebran y cuándo
          </h2>
          {view.gridCapital !== capital && (
            <p className="grid-note">
              Se muestran los {n} futuros de ${formatThousands(view.gridCapital)}, el monto
              calculado más cercano por debajo de ${formatThousands(capital)}.
            </p>
          )}
          <div className="top">
            <p className={`pct${ok ? ' ok' : ''}`} aria-hidden="true">
              {pct}
            </p>
            <div className="top-text">
              <p className="count num">
                {ruined} de {n} quiebran
              </p>
              <p className={`goal${ok ? ' ok' : ''}`}>
                {t > 0
                  ? `${ok ? '✓ Cumple' : '✗ No cumple'} la meta: ${goalText}`
                  : `Meta: ${goalText}`}
              </p>
            </div>
          </div>
          <p className="chart-title">
            ¿Cuándo quiebran?{' '}
            <span>De cada 100 aseguradoras, cuántas ya quebraron en cada momento</span>
          </p>
          <WhenChart ruinTimes={ruinTimes} horizon={horizonte} goal={goal} t={t} />
          <p className="caption num">{caption}</p>
          <p className="sr-only" role="status">
            {atEnd
              ? `${ruined} de ${n} quiebran: ${dec1(share * 100)} por ciento. ${ok ? 'Cumple' : 'No cumple'} la meta.`
              : ''}
          </p>
        </div>
      </section>
      <PlaybackBar
        playing={cursor.playing}
        playLabel={atEnd ? '↺ Repetir otra vez' : t > 0 ? '▶ Continuar' : `▶ Repetir ${n} veces`}
        onTogglePlay={cursor.toggle}
        onRestart={cursor.restart}
        onPrev={cursor.prev}
        onNext={cursor.next}
        onEnd={cursor.end}
        prevLabel="‹ Medio año"
        nextLabel="Medio año ›"
        prevAriaLabel="Retroceder medio año"
        nextAriaLabel="Avanzar medio año"
        speed={cursor.speed}
        onSpeedChange={cursor.setSpeed}
        progress={t / horizonte}
        progressLabel={`Año ${dec1(t)} de ${horizonte}`}
        atStart={cursor.atStart}
        atEnd={atEnd}
      />
    </>
  );
}
