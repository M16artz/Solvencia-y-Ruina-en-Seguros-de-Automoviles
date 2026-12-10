import { PlaybackBar } from './PlaybackBar';
import { ScenarioBand } from './ScenarioBand';
import { StoryLayout } from './StoryLayout';
import { useStoryScenario } from './useStoryScenario';

const noop = () => {};

/** Paso 4. Escena pendiente: la llenan los datos del motor vía API. */
export default function FijaOVariable() {
  const { scenario, save } = useStoryScenario();
  return (
    <StoryLayout
      step={3}
      title="¿Qué forma de cobrar necesita menos capital?"
      subtitle="Las dos primas con los mismos choques: así se ve por qué una aguanta más."
    >
      <ScenarioBand scenario={scenario} onSave={save}
        primaMode="readonly"
        primaReadonlyText="las dos, comparadas" />
      <section className="scene" aria-label="Las dos primas con los mismos choques" />
      <PlaybackBar
        disabled
        playing={false}
        playLabel="▶ Simular las dos"
        onTogglePlay={noop}
        onRestart={noop}
        onPrev={noop}
        onNext={noop}
        onEnd={noop}
        prevLabel="‹ Paso"
        nextLabel="Paso ›"
        prevAriaLabel="Paso anterior: medio año o un capital"
        nextAriaLabel="Paso siguiente: medio año o un capital"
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
