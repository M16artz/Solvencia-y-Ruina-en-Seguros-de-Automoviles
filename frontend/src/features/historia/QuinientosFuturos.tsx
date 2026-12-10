import { useMemo } from 'react';
import { useReducedMotion } from 'motion/react';
import { PlaybackBar } from './PlaybackBar';
import { ScenarioBand } from './ScenarioBand';
import { StoryLayout } from './StoryLayout';
import { useStorySweep } from './useStoryData';
import { useStoryScenario } from './useStoryScenario';
import { selectFutures } from './quinientos-futuros/data';
import { FuturesScene } from './quinientos-futuros/FuturesScene';
import '../../styles/historia-500-futuros.css';

const noop = () => {};

/** Paso 2. Los 500 futuros del motor para el escenario: cuántos quiebran y cuándo. */
export default function QuinientosFuturos() {
  const { scenario, save } = useStoryScenario();
  const sweep = useStorySweep();
  const reduced = !!useReducedMotion();
  const view = useMemo(
    () => (sweep.data ? selectFutures(sweep.data, scenario) : null),
    [sweep.data, scenario],
  );

  let message: { text: string; error: boolean } | null = null;
  if (sweep.isError)
    message = {
      text: `No se pudieron cargar los 500 futuros. ${sweep.error.message}`,
      error: true,
    };
  else if (sweep.isPending)
    message = {
      text: 'Simulando los futuros con el motor… la primera vez tarda unos segundos.',
      error: false,
    };
  else if (!view)
    message = { text: 'El motor no devolvió futuros para este escenario.', error: true };

  return (
    <StoryLayout
      step={1}
      title="¿Y si repetimos el futuro muchas veces?"
      subtitle="Un futuro es suerte; para un porcentaje hacen falta muchos."
    >
      <ScenarioBand scenario={scenario} onSave={save} />
      {view && !message ? (
        // Guardar otro escenario cambia la clave: datos nuevos y reproducción desde el inicio.
        <FuturesScene
          key={`${scenario.prima}-${scenario.capital}`}
          view={view}
          capital={scenario.capital}
          reduced={reduced}
        />
      ) : (
        <>
          <section
            className="scene futuros-scene"
            aria-label="Cuántas aseguradoras quiebran y cuándo"
          >
            {message && (
              <p
                className={`scene-msg${message.error ? ' err' : ''}`}
                role={message.error ? 'alert' : 'status'}
              >
                {message.text}
              </p>
            )}
          </section>
          <PlaybackBar
            disabled
            playing={false}
            playLabel="▶ Repetir 500 veces"
            onTogglePlay={noop}
            onRestart={noop}
            onPrev={noop}
            onNext={noop}
            onEnd={noop}
            prevLabel="‹ Medio año"
            nextLabel="Medio año ›"
            prevAriaLabel="Retroceder medio año"
            nextAriaLabel="Avanzar medio año"
            speed={1}
            onSpeedChange={noop}
            progress={0}
            progressLabel=""
            atStart
            atEnd
          />
        </>
      )}
    </StoryLayout>
  );
}
