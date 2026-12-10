import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api, type Metadata } from '../api/client';

export const useConfig = (mode: 'dev' | 'official' = 'dev') =>
  useQuery({ queryKey: ['config', mode], queryFn: () => api.config(mode), staleTime: Infinity });
export const useSystem = () =>
  useQuery({ queryKey: ['system'], queryFn: api.system, staleTime: 30000 });
export function useRun<T extends Metadata, V>(key: string, execute: (variables: V) => Promise<T>) {
  const client = useQueryClient();
  return useMutation({
    mutationKey: [key],
    mutationFn: execute,
    onSuccess: (data) => {
      client.setQueryData(['last-result'], data);
      client.setQueryData([key, 'result'], data);
    },
  });
}
