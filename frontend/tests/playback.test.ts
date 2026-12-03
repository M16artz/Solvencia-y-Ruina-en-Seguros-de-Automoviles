import { describe, it, expect, beforeEach } from 'vitest';
import { usePlayback } from '../src/stores/lab';

describe('reproducción reversible de eventos', () => {
  beforeEach(() => usePlayback.getState().reset());
  it('limita los extremos y permite volver a cualquier evento sin cambiar los datos científicos', () => {
    const p = usePlayback.getState();
    p.seek(100, 12);
    expect(usePlayback.getState().index).toBe(12);
    p.seek(4, 12);
    expect(usePlayback.getState().index).toBe(4);
    p.seek(-3, 12);
    expect(usePlayback.getState().index).toBe(0);
  });
  it('reinicia y pausa conservando la velocidad seleccionada', () => {
    const p = usePlayback.getState();
    p.setSpeed(2);
    p.play(true);
    p.seek(5, 12);
    p.reset();
    expect(usePlayback.getState()).toMatchObject({ playing: false, index: 0, speed: 2 });
  });
});
