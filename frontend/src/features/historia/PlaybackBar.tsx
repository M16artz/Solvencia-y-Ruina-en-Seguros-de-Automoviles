import { useId } from 'react';
import { useReducedMotion } from 'motion/react';

export type Speed = 1 | 2 | 4;

export interface PlaybackBarProps {
  playing: boolean;
  /** Texto del botón principal cuando no reproduce, por ejemplo "▶ Ver los cinco años". */
  playLabel: string;
  onTogglePlay: () => void;
  onRestart: () => void;
  onPrev: () => void;
  onNext: () => void;
  onEnd: () => void;
  prevLabel: string;
  nextLabel: string;
  prevAriaLabel: string;
  nextAriaLabel: string;
  speed: Speed;
  onSpeedChange: (speed: Speed) => void;
  /** Avance de 0 a 1. */
  progress: number;
  progressLabel: string;
  atStart: boolean;
  atEnd: boolean;
  /** Sin datos todavía: todos los controles quedan deshabilitados. */
  disabled?: boolean;
}

const SPEEDS: Speed[] = [1, 2, 4];

/** Barra de reproducción siempre visible bajo la escena; la pantalla la controla. */
export function PlaybackBar(p: PlaybackBarProps) {
  const id = useId();
  const reduced = !!useReducedMotion();
  const off = !!p.disabled;
  const fill = Math.max(0, Math.min(1, p.progress)) * 100;
  return (
    <div className="playbar" role="group" aria-label="Reproducción">
      <button
        type="button"
        className="btn primary play"
        disabled={off || reduced}
        title={reduced ? 'Movimiento reducido: avanza paso a paso' : undefined}
        onClick={p.onTogglePlay}
      >
        {reduced ? 'Sin animación' : p.playing ? '❚❚ Pausa' : p.playLabel}
      </button>
      <button
        type="button"
        className="btn text"
        disabled={off || p.atStart}
        onClick={p.onRestart}
      >
        ⏮ Desde el inicio
      </button>
      <div className="pair" role="group" aria-label="Paso a paso">
        <button
          type="button"
          className="btn"
          aria-label={p.prevAriaLabel}
          disabled={off || p.atStart}
          onClick={p.onPrev}
        >
          {p.prevLabel}
        </button>
        <button
          type="button"
          className="btn"
          aria-label={p.nextAriaLabel}
          disabled={off || p.atEnd}
          onClick={p.onNext}
        >
          {p.nextLabel}
        </button>
      </div>
      <button type="button" className="btn text" disabled={off || p.atEnd} onClick={p.onEnd}>
        Ver el final ⏭
      </button>
      <fieldset>
        <legend>Velocidad</legend>
        <div className="chips sm">
          {SPEEDS.map((s) => (
            <label key={s}>
              <input
                type="radio"
                name={`${id}-speed`}
                value={s}
                checked={p.speed === s}
                disabled={off || reduced}
                onChange={() => p.onSpeedChange(s)}
              />
              <span>{s}×</span>
            </label>
          ))}
        </div>
      </fieldset>
      <div className="progress" aria-hidden="true">
        <div className="track">
          <div className="fill" style={{ width: `${fill.toFixed(1)}%` }} />
        </div>
        <div className="label">{p.progressLabel}</div>
      </div>
    </div>
  );
}
