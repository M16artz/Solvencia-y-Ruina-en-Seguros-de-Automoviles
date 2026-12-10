import type { components } from './schema';
export type Schema = components['schemas'];
export type Metadata = Omit<Schema['Respuesta_Experimento_'], 'resultados'>;
export type Experiment = Schema['Respuesta_Experimento_'];
export type Trajectory = Schema['Respuesta_Trayectorias_'];
export type Distribution = Schema['Respuesta_Distribucion_'];
export type Sequence = Schema['Respuesta_Secuencia_'];
export type Validation = Schema['Respuesta_list_ResultadoPrueba__'];
export type StorySweep = Schema['Respuesta_HistoriaBarrido_'];
export type StoryFutures = Schema['Respuesta_HistoriaFuturos_'];

export class ApiError extends Error {
  constructor(
    public status: number,
    public state: string,
    message: string,
  ) {
    super(message);
  }
}

export async function request<T>(path: string, body?: unknown, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`/api/v1${path}`, {
    method: body === undefined ? 'GET' : 'POST',
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal,
  });
  if (!response.ok) {
    const error = (await response.json()) as Schema['ErrorHTTP'];
    throw new ApiError(response.status, error.estado, [error.mensaje, ...error.detalles].join(' '));
  }
  return response.json() as Promise<T>;
}

export const api = {
  health: () => request<Schema['Salud']>('/health'),
  system: () => request<Schema['Sistema']>('/system'),
  config: (mode: 'dev' | 'official') => request<Schema['Configuracion']>(`/config/${mode}`),
  sequence: (body: Schema['SecuenciaSolicitud']) => request<Sequence>('/random/sequence', body),
  distribution: (
    type: 'exponential' | 'gamma',
    body: Schema['DistribucionSolicitud'],
    trace = false,
  ) => request<Distribution>(`/distributions/${type}${trace ? '/trace' : ''}`, body),
  actuarial: (capital: number) =>
    request<Schema['Respuesta_Actuarial_']>('/actuarial/evaluate', { capital }),
  trajectory: (body: Schema['TrayectoriaSolicitud']) =>
    request<Trajectory>('/simulation/compare', body),
  monteCarlo: (body: Schema['MonteCarloSolicitud']) =>
    request<Experiment>('/monte-carlo/run', body),
  experiments: () => request<Schema['ResumenExperimento'][]>('/experiments'),
  experiment: (id: string) => request<Experiment>(`/experiments/${encodeURIComponent(id)}`),
  official: () => request<Experiment>('/results/official'),
  validation: (body: Schema['ValidacionSolicitud']) =>
    request<Validation>('/random/validate', body),
  validationReport: (mode: 'dev' | 'official') => request<Validation>(`/validation?modo=${mode}`),
  historiaBarrido: (body: Schema['HistoriaBarridoSolicitud'], signal?: AbortSignal) =>
    request<StorySweep>('/historia/barrido', body, signal),
  historiaFuturos: (body: Schema['HistoriaFuturosSolicitud'], signal?: AbortSignal) =>
    request<StoryFutures>('/historia/futuros', body, signal),
};
