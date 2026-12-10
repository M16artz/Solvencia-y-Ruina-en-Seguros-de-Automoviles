import { PlaybackBar } from './PlaybackBar';
import { ScenarioBand } from './ScenarioBand';
import { StoryLayout } from './StoryLayout';
import { useStoryScenario } from './useStoryScenario';

const noop = () => {};

/** Paso 2. Escena pendiente: la llenan los datos del motor vía API. */
export default function QuinientosFuturos() {
  const { scenario, save } = useStoryScenario();
  return (
    <StoryLayout
      step={1}
      title="¿Y si repetimos el futuro muchas veces?"
      subtitle="Un futuro es suerte; para un porcentaje hacen falta muchos."
    >
      <ScenarioBand scenario={scenario} onSave={save} />
      <section className="scene" aria-label="Cuántas aseguradoras quiebran y cuándo" />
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
    </StoryLayout>
  );
}
