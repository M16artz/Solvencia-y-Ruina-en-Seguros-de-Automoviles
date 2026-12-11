import { useEffect, useMemo, useState } from 'react';
import { useReducedMotion } from 'motion/react';
import { ApiError, type Schema } from '../../api/client';
import { PlaybackBar, type PlaybackBarProps, type Speed } from './PlaybackBar';
import { ScenarioBand } from './ScenarioBand';
import { StoryLayout } from './StoryLayout';
import { useStoryFutures } from './useStoryData';
import { useStoryScenario } from './useStoryScenario';
import { dec1, Escena, EscenaMensaje } from './un-futuro/Escena';
import '../../styles/historia-un-futuro.css';

/** Milisegundos que dura un año de simulación a velocidad 1×. */
const YEAR_MS = 6000;

const BAR_LABELS = {
  prevLabel: '‹ Choque',
  nextLabel: 'Choque ›',
  prevAriaLabel: 'Choque anterior',
  nextAriaLabel: 'Siguiente choque',
} as const;

const noop = () => {};

/** Paso 1. Un futuro del motor (réplica 0), recorrido choque a choque. */
export default function UnFuturoPosible() {
  const { scenario, save } = useStoryScenario();
  const { data, error } = useStoryFutures(scenario.capital, [scenario.prima], [0]);
  const futuro = data?.resultados.futuros[0];
  return (
    <StoryLayout
      step={0}
      title="¿Qué le pasa a la caja en cinco años de choques?"
      subtitle="Un solo futuro hace visible qué significa quebrar."
    >
      <ScenarioBand scenario={scenario} onSave={save} />
      {futuro ? (
        <Reproductor
          key={`${scenario.prima}-${scenario.capital}`}
          futuro={futuro}
          horizonte={data.horizonte}
          capital={data.resultados.capital}
        />
      ) : (
        <>
          <EscenaMensaje
            error={
              error
                ? error instanceof ApiError
                  ? error.message
                  : 'Revisa que la API esté encendida.'
                : data
                  ? 'El motor no devolvió ningún futuro.'
                  : undefined
            }
          />
          <PlaybackBar
            disabled
            playing={false}
            playLabel="▶ Ver los cinco años"
            onTogglePlay={noop}
            onRestart={noop}
            onPrev={noop}
            onNext={noop}
            onEnd={noop}
            {...BAR_LABELS}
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

interface ReproductorProps {
  futuro: Schema['FuturoHistoria'];
  horizonte: number;
  capital: number;
}

/** Escena y barra de reproducción: un índice sobre los eventos que devolvió el motor. */
function Reproductor({ futuro, horizonte, capital }: ReproductorProps) {
  const reduced = !!useReducedMotion();
  // El futuro termina en el choque de la quiebra; lo que el motor registra después no se muestra.
  const eventos = useMemo(() => {
    const ruina = futuro.eventos.findIndex((e) => e.tiempo_ruina !== null);
    return ruina < 0 ? futuro.eventos : futuro.eventos.slice(0, ruina + 1);
  }, [futuro]);
  const ultimo = eventos.length - 1;
  const [actual, setActual] = useState(reduced ? ultimo : 0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState<Speed>(1);
  const terminado = actual >= ultimo;

  useEffect(() => {
    if (!playing || actual >= ultimo) return;
    const espera = Math.max(
      60,
      ((eventos[actual + 1].tiempo - eventos[actual].tiempo) * YEAR_MS) / speed,
    );
    const id = setTimeout(() => {
      setActual(actual + 1);
      if (actual + 1 >= ultimo) setPlaying(false);
    }, espera);
    return () => clearTimeout(id);
  }, [playing, actual, ultimo, eventos, speed]);

  const ir = (i: number) => {
    setPlaying(false);
    setActual(i);
  };
  const siguiente = () => {
    const i = eventos.findIndex((e, k) => k > actual && e.evento === 'siniestro');
    ir(i < 0 ? ultimo : i);
  };
  const anterior = () => {
    let i = actual - 1;
    while (i > 0 && eventos[i].evento !== 'siniestro') i--;
    ir(Math.max(0, i));
  };
  const alternar = () => {
    if (playing) return setPlaying(false);
    if (terminado) setActual(0);
    setPlaying(true);
  };

  const ev = eventos[actual];
  const n = ev.cantidad_siniestros;
  const bar: PlaybackBarProps = {
    playing,
    playLabel: terminado ? '↺ Ver otra vez' : actual > 0 ? '▶ Continuar' : '▶ Ver los cinco años',
    onTogglePlay: alternar,
    onRestart: () => ir(0),
    onPrev: anterior,
    onNext: siguiente,
    onEnd: () => ir(ultimo),
    ...BAR_LABELS,
    speed,
    onSpeedChange: setSpeed,
    progress: ev.tiempo / horizonte,
    progressLabel: `Año ${dec1(ev.tiempo)} de ${horizonte} · ${n} ${n === 1 ? 'choque' : 'choques'}`,
    atStart: actual === 0,
    atEnd: terminado,
  };
  return (
    <>
      <Escena
        eventos={eventos}
        actual={actual}
        horizonte={horizonte}
        capital={capital}
        tiempoRuina={futuro.tiempo_ruina}
        terminado={terminado}
        playing={playing}
      />
      <PlaybackBar {...bar} />
    </>
  );
}
