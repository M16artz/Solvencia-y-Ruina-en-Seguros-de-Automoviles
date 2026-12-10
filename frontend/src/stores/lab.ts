import { create } from 'zustand';

type UI = {
  mode: 'dev' | 'official';
  presentation: boolean;
  animations: boolean;
  seed: number;
  capital: number;
  samples: number;
  replicas: number;
  selectedExperiment: string;
  set: (patch: Partial<Omit<UI, 'set'>>) => void;
};
export const useLab = create<UI>((set) => ({
  mode: 'dev',
  presentation: false,
  animations: true,
  seed: 12345,
  capital: 50000,
  samples: 200,
  replicas: 100,
  selectedExperiment: '',
  set,
}));

type Playback = {
  index: number;
  playing: boolean;
  speed: number;
  seek: (index: number, max: number) => void;
  play: (value: boolean) => void;
  setSpeed: (speed: number) => void;
  reset: () => void;
};
export const usePlayback = create<Playback>((set) => ({
  index: 0,
  playing: false,
  speed: 1,
  seek: (index, max) => set({ index: Math.max(0, Math.min(index, max)) }),
  play: (playing) => set({ playing }),
  setSpeed: (speed) => set({ speed }),
  reset: () => set({ index: 0, playing: false }),
}));
