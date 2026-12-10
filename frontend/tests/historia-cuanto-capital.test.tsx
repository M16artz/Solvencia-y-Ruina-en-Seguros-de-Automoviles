import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import type { Schema } from '../src/api/client';
import { StoryRoutes } from '../src/features/historia/StoryRoutes';

type Capital = Schema['CapitalHistoria'];

const resumen = (ruina: boolean): Schema['FuturoResumen'] => ({
  ruina,
  tiempo_ruina: ruina ? 1.5 : null,
  capital_final: ruina ? -800 : 40000,
  prima_media_anual: 72000,
});

const cap = (capital: number, psi: number, lo: number, hi: number, ruinas: number): Capital => ({
  capital,
  ruinas,
  probabilidad_ruina: psi,
  ic_inferior: lo,
  ic_superior: hi,
  futuros: [resumen(true), resumen(false)],
});

// u* de la API (30.000) a propósito distinto del primer capital con ψ ≤ 0,05 (20.000):
// si el navegador recalculara el capital mínimo, la prueba fallaría.
const SWEEP: Schema['HistoriaBarrido'] = {
  capitales: [0, 10000, 20000, 30000],
  umbral_ruina: 0.05,
  nivel_confianza: 0.95,
  emparejamiento: 'misma réplica',
  segundos: 3,
  politicas: [
    {
      politica: 'fija',
      capital_optimo: 30000,
      capitales: [
        cap(0, 0.5, 0.456, 0.544, 250),
        cap(10000, 0.2, 0.166, 0.238, 100),
        cap(20000, 0.04, 0.026, 0.061, 20),
        cap(30000, 0.01, 0.004, 0.023, 5),
      ],
    },
    {
      politica: 'variable',
      capital_optimo: null,
      capitales: [
        cap(0, 0.62, 0.577, 0.661, 310),
        cap(10000, 0.4, 0.358, 0.444, 200),
        cap(20000, 0.3, 0.261, 0.342, 150),
        cap(30000, 0.12, 0.094, 0.152, 60),
      ],
    },
  ],
};

const evento = (tiempo: number, anterior: number, reserva: number): Schema['Evento'] => ({
  tiempo,
  reserva,
  evento: 'siniestro',
  tasa_prima: 72000,
  reserva_anterior: anterior,
  monto: anterior - reserva,
  tasa_aplicada: 72000,
  primas_acumuladas: 0,
  siniestros_acumulados: 0,
  cantidad_siniestros: 1,
  capital_minimo: reserva,
  tiempo_ruina: null,
});

function futuresFor(body: Schema['HistoriaFuturosSolicitud']): Schema['HistoriaFuturos'] {
  return {
    capital: body.capital,
    capital_malla: body.capital,
    indice_malla: 0,
    emparejamiento: 'misma réplica',
    futuros: [
      {
        replica: 0,
        politica: body.politicas[0],
        ruina: true,
        tiempo_ruina: 1.5,
        capital_final: -800,
        primas_por_anio: [72000],
        eventos: [evento(1.5, body.capital + 5000, -800)],
      },
      {
        replica: 1,
        politica: body.politicas[0],
        ruina: false,
        tiempo_ruina: null,
        capital_final: body.capital + 60000,
        primas_por_anio: [72000, 72000, 72000, 72000, 72000],
        eventos: [evento(2, body.capital + 30000, body.capital + 20000)],
      },
    ],
  };
}

const envelope = (resultados: unknown) => ({
  id: 'x',
  estado: 'disponible',
  clasificacion: 'didactico',
  semilla: 12345,
  horizonte: 5,
  replicas: 500,
  unidades: {},
  procedencia: 'motor',
  commit: null,
  cambios_locales: null,
  fecha: null,
  advertencias: [],
  resultados,
});

function stubApi(sweepError?: string) {
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    const body = init?.body ? JSON.parse(String(init.body)) : {};
    if (url.endsWith('/historia/barrido')) {
      if (sweepError)
        return {
          ok: false,
          status: 503,
          json: async () => ({ estado: 'ocupado', mensaje: sweepError, detalles: [] }),
        };
      return { ok: true, status: 200, json: async () => envelope(SWEEP) };
    }
    if (url.endsWith('/historia/futuros'))
      return { ok: true, status: 200, json: async () => envelope(futuresFor(body)) };
    throw new Error(`ruta inesperada ${url}`);
  });
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

function renderScreen(query: string) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[`/cuanto-capital${query}`]}>
        <StoryRoutes />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const scene = () => screen.getByRole('region', { name: 'Simulación de capitales' });
const bars = () => within(scene()).queryAllByRole('img', { name: /quiebran/ });

beforeEach(() => vi.useRealTimers());
afterEach(() => vi.unstubAllGlobals());

describe('¿Cuánto capital?', () => {
  it('al final muestra un ψ de la API por cada capital de la malla y su u*', async () => {
    const fetchMock = stubApi();
    const user = userEvent.setup();
    renderScreen('?prima=fija&capital=20000');
    expect(await within(scene()).findByText(/primera vez tarda/)).toBeVisible();
    const end = await screen.findByRole('button', { name: 'Ver el final ⏭' });
    await vi.waitFor(() => expect(end).toBeEnabled());
    expect(bars()).toHaveLength(0);
    await user.click(end);
    const labels = bars().map((b) => b.getAttribute('aria-label'));
    expect(labels).toEqual([
      '$0: quiebran 50 de cada 100 (entre 45,6 y 54,4)',
      '$10.000: quiebran 20 de cada 100 (entre 16,6 y 23,8)',
      '$20.000: quiebran 4 de cada 100 (entre 2,6 y 6,1)',
      '$30.000: quiebran 1 de cada 100 (entre 0,4 y 2,3) · el mínimo que cumple la meta',
    ]);
    const answer = within(scene()).getByRole('status');
    expect(answer).toHaveTextContent('Con prima fija necesita $30.000');
    expect(answer).toHaveTextContent('Con menos de $30.000 quiebra demasiado seguido.');
    expect(answer).not.toHaveTextContent('$20.000');
    // El capital tipeado (en la malla) queda marcado sobre el barrido.
    expect(within(scene()).getByText('Tu dinero: $20.000')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Ver el final ⏭' })).toBeDisabled();
    // Solo se pide el barrido una vez; el abanico usa futuros reales del motor.
    const sweepCalls = fetchMock.mock.calls.filter(([u]) => String(u).endsWith('/barrido'));
    expect(sweepCalls).toHaveLength(1);
    expect(await within(scene()).findByText(/de estas 2 líneas/)).toBeVisible();
    const futures = fetchMock.mock.calls.find(([u]) => String(u).endsWith('/futuros'));
    const req = JSON.parse(String(futures?.[1]?.body));
    expect(req.capital).toBe(20000);
    expect(req.politicas).toEqual(['fija']);
    expect(req.replicas.length).toBeLessThanOrEqual(100);
  });

  it('a mitad de la reproducción solo muestra los capitales revelados', async () => {
    stubApi();
    const user = userEvent.setup();
    renderScreen('?prima=fija&capital=20000');
    const next = await screen.findByRole('button', { name: 'Siguiente capital' });
    await vi.waitFor(() => expect(next).toBeEnabled());
    await user.click(next);
    await user.click(next);
    expect(bars().map((b) => b.getAttribute('aria-label'))).toEqual([
      '$0: quiebran 50 de cada 100 (entre 45,6 y 54,4)',
      '$10.000: quiebran 20 de cada 100 (entre 16,6 y 23,8)',
    ]);
    expect(within(scene()).queryByRole('status')).toBeNull();
    expect(screen.getByText('2 de 4 capitales')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Capital anterior' }));
    expect(bars()).toHaveLength(1);
  });

  it('reproducir revela los capitales uno a uno hasta la respuesta', async () => {
    stubApi();
    const user = userEvent.setup();
    renderScreen('?prima=fija&capital=20000');
    const play = await screen.findByRole('button', { name: '▶ Simular capitales' });
    await vi.waitFor(() => expect(play).toBeEnabled());
    await user.click(screen.getByRole('radio', { name: '4×' }));
    await user.click(play);
    expect(screen.getByRole('button', { name: '❚❚ Pausa' })).toBeEnabled();
    await vi.waitFor(() => expect(bars().length).toBe(1), { timeout: 2000 });
    await vi.waitFor(() => expect(within(scene()).getByRole('status')).toBeVisible(), {
      timeout: 3000,
    });
    expect(bars()).toHaveLength(4);
    expect(screen.getByRole('button', { name: '↺ Simular otra vez' })).toBeEnabled();
  });

  it('dice en español cuando ningún capital alcanza y sigue al escenario guardado', async () => {
    stubApi();
    const user = userEvent.setup();
    renderScreen('?prima=fija&capital=25000');
    const end = await screen.findByRole('button', { name: 'Ver el final ⏭' });
    await vi.waitFor(() => expect(end).toBeEnabled());
    await user.click(end);
    expect(within(scene()).getByRole('status')).toHaveTextContent('$30.000');
    // Capital fuera de la malla: se marca su posición sin inventar un ψ.
    expect(within(scene()).getByText('Tu dinero: $25.000')).toBeInTheDocument();
    expect(bars().some((b) => b.getAttribute('aria-label')?.includes('$25.000'))).toBe(false);
    await user.click(screen.getByRole('radio', { name: 'Variable' }));
    await user.click(screen.getByRole('button', { name: 'Guardar cambios' }));
    await user.click(screen.getByRole('button', { name: 'Ver el final ⏭' }));
    expect(bars()[3]).toHaveAttribute(
      'aria-label',
      '$30.000: quiebran 12 de cada 100 (entre 9,4 y 15,2)',
    );
    expect(within(scene()).getByRole('status')).toHaveTextContent(
      'Con prima variable, ni con $30.000 alcanza',
    );
  });

  it('muestra el error de la API en español dentro de la escena', async () => {
    stubApi('El motor está ocupado con otro experimento.');
    renderScreen('?prima=fija&capital=20000');
    const alert = await within(scene()).findByRole('alert');
    expect(alert).toHaveTextContent(
      'No se pudo simular los capitales. El motor está ocupado con otro experimento.',
    );
    expect(screen.getByRole('button', { name: 'Ver el final ⏭' })).toBeDisabled();
  });
});
