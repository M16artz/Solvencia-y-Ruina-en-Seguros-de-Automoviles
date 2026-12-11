import { useEffect, useState } from 'react';
import { useReducedMotion } from 'motion/react';
import { PlaybackBar, type Speed } from './PlaybackBar';
import { ScenarioBand } from './ScenarioBand';
import { StoryLayout } from './StoryLayout';
import { useStoryScenario } from './useStoryScenario';
import { useStorySweep } from './useStoryData';
import type { Prima } from './scenario';
import { SweepBars } from './cuanto-capital/SweepBars';
import { WhyFan } from './cuanto-capital/WhyFan';
import { money, per100 } from './cuanto-capital/format';
import '../../styles/historia-cuanto-capital.css';

/** Tiempo que tarda en revelarse cada capital a velocidad 1×. */
const MS_PER_CAPITAL = 900;

/** Paso 3. Barrido del motor: probabilidad de quiebra por capital, revelada capital a capital. */
export default function CuantoCapital() {
  const { scenario, save } = useStoryScenario();
  const sweep = useStorySweep();
  const reduced = !!useReducedMotion();
  const [speed, setSpeed] = useState<Speed>(1);
  const [playing, setPlaying] = useState(false);
  // null: posición inicial (sin revelar, o todo revelado si se reduce el movimiento).
  const [cursor, setCursor] = useState<number | null>(null);
  const [cursorPrima, setCursorPrima] = useState<Prima>(scenario.prima);

  // Otra prima guardada: el barrido mostrado es otro, la reproducción vuelve a empezar.
  if (cursorPrima !== scenario.prima) {
    setCursorPrima(scenario.prima);
    setCursor(null);
    setPlaying(false);
  }

  const data = sweep.data?.resultados;
  const politica = data?.politicas.find((p) => p.politica === scenario.prima);
  const n = politica?.capitales.length ?? 0;
  const revealed = cursor ?? (reduced ? n : 0);
  const finished = n > 0 && revealed >= n;

  useEffect(() => {
    if (!playing || revealed >= n) return;
    const id = setTimeout(() => {
      setCursor(revealed + 1);
      if (revealed + 1 >= n) setPlaying(false);
    }, MS_PER_CAPITAL / speed);
    return () => clearTimeout(id);
  }, [playing, revealed, n, speed]);

  const go = (k: number) => {
    setPlaying(false);
    setCursor(Math.max(0, Math.min(n, k)));
  };
  const togglePlay = () => {
    if (playing) return setPlaying(false);
    if (finished) setCursor(0);
    setPlaying(true);
  };

  // El abanico sigue al último capital revelado mientras se simula; si no, al capital elegido.
  const focus =
    politica && revealed > 0 && !finished ? politica.capitales[revealed - 1].capital : scenario.capital;
  const punto = politica?.capitales.find((c) => c.capital === focus);
  const atScenario = politica?.capitales.find((c) => c.capital === scenario.capital);
  const name = scenario.prima === 'fija' ? 'prima fija' : 'prima variable';
  const optimo = politica?.capital_optimo ?? null;

  let body;
  if (sweep.isError)
    body = (
      <p className="cc-state" role="alert">
        {`No se pudo simular los capitales. ${sweep.error.message}`}
      </p>
    );
  else if (sweep.isPending)
    body = (
      <p className="cc-state" role="status">
        Simulando los futuros con cada capital… la primera vez tarda unos segundos.
      </p>
    );
  else if (!data || !politica)
    body = (
      <p className="cc-state" role="alert">
        El motor no devolvió resultados para esta prima.
      </p>
    );
  else
    body = (
      <div className="cc-visual">
        <WhyFan capital={focus} prima={scenario.prima} punto={punto} />
        <div className="col">
          <p className="guide">Cada barra: de cada 100 futuros, cuántos quiebran con ese dinero.</p>
          <SweepBars
            capitales={politica.capitales}
            revealed={revealed}
            optimo={optimo}
            umbral={data.umbral_ruina}
            capital={scenario.capital}
            onPick={(capital) => save({ ...scenario, capital })}
          />
          {finished ? (
            <div className="answer" role="status">
              <p className="ans-line">
                {optimo !== null ? (
                  <>
                    {`Con ${name} necesita `}
                    <b className="num">{money(optimo)}</b>
                  </>
                ) : (
                  `Con ${name}, ni con ${money(politica.capitales[n - 1].capital)} alcanza`
                )}
              </p>
              <p className="ans-sub num">
                {optimo !== null
                  ? optimo > 0
                    ? `Con menos de ${money(optimo)} quiebra demasiado seguido.`
                    : 'Desde $0 ya cumple la meta.'
                  : atScenario
                    ? `Con ${money(atScenario.capital)} quiebran ${per100(atScenario.probabilidad_ruina)} de cada 100.`
                    : ''}
              </p>
            </div>
          ) : (
            <p className="waiting">
              {revealed > 0
                ? 'La respuesta aparece al terminar todos los capitales.'
                : 'Pulsa «Simular capitales» para ver la respuesta.'}
            </p>
          )}
        </div>
      </div>
    );

  return (
    <StoryLayout
      step={2}
      title="¿Con cuánto dinero debe arrancar?"
      subtitle="Meta: que quiebre en 5 de cada 100 futuros o menos."
    >
      <ScenarioBand scenario={scenario} onSave={save} />
      <section className="scene" aria-label="Simulación de capitales">
        {body}
      </section>
      <PlaybackBar
        disabled={n === 0}
        playing={playing}
        playLabel={
          finished ? '↺ Simular otra vez' : revealed > 0 ? '▶ Continuar' : '▶ Simular capitales'
        }
        onTogglePlay={togglePlay}
        onRestart={() => go(0)}
        onPrev={() => go(revealed - 1)}
        onNext={() => go(revealed + 1)}
        onEnd={() => go(n)}
        prevLabel="‹ Capital"
        nextLabel="Capital ›"
        prevAriaLabel="Capital anterior"
        nextAriaLabel="Siguiente capital"
        speed={speed}
        onSpeedChange={setSpeed}
        progress={n ? revealed / n : 0}
        progressLabel={finished ? `${n} de ${n} capitales · listo` : `${revealed} de ${n} capitales`}
        atStart={revealed <= 0}
        atEnd={finished}
      />
    </StoryLayout>
  );
}
