import { useQuery } from '@tanstack/react-query';
import { api } from '../../api/client';
import type { Prima } from './scenario';

/** Semilla fija de la historia: el mismo público ve siempre los mismos futuros. */
export const STORY_SEED = 12345;

/** Barrido del motor: 12 capitales × 500 futuros × 2 políticas. Determinista, se pide una vez. */
export const useStorySweep = () =>
  useQuery({
    queryKey: ['historia', 'barrido', STORY_SEED],
    queryFn: ({ signal }) => api.historiaBarrido({ semilla: STORY_SEED }, signal),
    staleTime: Infinity,
    gcTime: Infinity,
  });

/** Futuros con sus eventos (choques) para un capital: réplica k coincide con la k del barrido. */
export const useStoryFutures = (capital: number, politicas: Prima[], replicas: number[]) =>
  useQuery({
    queryKey: ['historia', 'futuros', STORY_SEED, capital, politicas.join(), replicas.join()],
    queryFn: ({ signal }) =>
      api.historiaFuturos({ semilla: STORY_SEED, capital, politicas, replicas }, signal),
    staleTime: Infinity,
  });
