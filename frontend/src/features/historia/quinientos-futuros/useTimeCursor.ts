import { useEffect, useState } from 'react';
import type { Speed } from '../PlaybackBar';

/** Segundos reales que dura un año a velocidad 1×. */
const YEAR_SECONDS = 4;
const STEP_YEARS = 0.5;
const EPS = 1e-9;

/**
 * Cursor de tiempo sobre el horizonte, en años. Solo recorre los datos del motor:
 * no simula nada. Con movimiento reducido arranca en el final.
 */
export function useTimeCursor(horizon: number, reduced: boolean) {
  const [t, setT] = useState(reduced ? horizon : 0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState<Speed>(1);

  const now = Math.min(t, horizon);
  // Al llegar al final la reproducción se detiene sola.
  const running = playing && now < horizon;

  useEffect(() => {
    if (!running) return;
    let last = performance.now();
    let frame = requestAnimationFrame(function tick(stamp) {
      const dt = Math.max(0, Math.min(0.1, (stamp - last) / 1000));
      last = stamp;
      setT((prev) => Math.min(horizon, prev + (dt * speed) / YEAR_SECONDS));
      frame = requestAnimationFrame(tick);
    });
    return () => cancelAnimationFrame(frame);
  }, [running, speed, horizon]);

  const stop = (next: number) => {
    setPlaying(false);
    setT(Math.max(0, Math.min(horizon, next)));
  };
  return {
    t: now,
    playing: running,
    speed,
    setSpeed,
    atStart: now <= 0,
    atEnd: now >= horizon,
    toggle: () => {
      if (running) return setPlaying(false);
      if (now >= horizon) setT(0);
      setPlaying(true);
    },
    restart: () => stop(0),
    prev: () => stop(Math.ceil(now / STEP_YEARS - EPS) * STEP_YEARS - STEP_YEARS),
    next: () => stop(Math.floor(now / STEP_YEARS + EPS) * STEP_YEARS + STEP_YEARS),
    end: () => stop(horizon),
  };
}
