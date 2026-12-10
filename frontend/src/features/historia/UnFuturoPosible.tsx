import { PlaybackBar } from './PlaybackBar';
import { ScenarioBand } from './ScenarioBand';
import { StoryLayout } from './StoryLayout';
import { useStoryScenario } from './useStoryScenario';

const noop = () => {};

/** Paso 1. Escena pendiente: la llenan los datos del motor vía API. */
export default function UnFuturoPosible() {
  const { scenario, save } = useStoryScenario();
  return (
    <StoryLayout
      step={0}
      title="¿Qué le pasa a la caja en cinco años de choques?"
      subtitle="Un solo futuro hace visible qué significa quebrar."
    >
      <ScenarioBand scenario={scenario} onSave={save} />
      <section className="scene" aria-label="Un futuro: choques, reclamos y caja" />
      <PlaybackBar
        disabled
        playing={false}
        playLabel="▶ Ver los cinco años"
        onTogglePlay={noop}
        onRestart={noop}
        onPrev={noop}
        onNext={noop}
        onEnd={noop}
        prevLabel="‹ Choque"
        nextLabel="Choque ›"
        prevAriaLabel="Choque anterior"
        nextAriaLabel="Siguiente choque"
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
