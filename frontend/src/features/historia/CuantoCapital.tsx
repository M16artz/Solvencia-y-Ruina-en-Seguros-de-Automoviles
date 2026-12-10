import { PlaybackBar } from './PlaybackBar';
import { ScenarioBand } from './ScenarioBand';
import { StoryLayout } from './StoryLayout';
import { useStoryScenario } from './useStoryScenario';

const noop = () => {};

/** Paso 3. Escena pendiente: la llenan los datos del motor vía API. */
export default function CuantoCapital() {
  const { scenario, save } = useStoryScenario();
  return (
    <StoryLayout
      step={2}
      title="¿Con cuánto dinero debe arrancar?"
      subtitle="Meta: que quiebre en 5 de cada 100 futuros o menos."
    >
      <ScenarioBand scenario={scenario} onSave={save} />
      <section className="scene" aria-label="Simulación de capitales" />
      <PlaybackBar
        disabled
        playing={false}
        playLabel="▶ Simular capitales"
        onTogglePlay={noop}
        onRestart={noop}
        onPrev={noop}
        onNext={noop}
        onEnd={noop}
        prevLabel="‹ Capital"
        nextLabel="Capital ›"
        prevAriaLabel="Capital anterior"
        nextAriaLabel="Siguiente capital"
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
