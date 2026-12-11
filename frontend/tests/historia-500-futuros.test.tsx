import { afterEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import type { Schema } from '../src/api/client';
import { StoryRoutes } from '../src/features/historia/StoryRoutes';

type Futuro = Schema['FuturoResumen'];

const futuro = (tiempo_ruina: number | null): Futuro => ({
  ruina: tiempo_ruina !== null,
  tiempo_ruina,
  capital_final: tiempo_ruina === null ? 30000 : -500,
  prima_media_anual: 72000,
});

const capital = (u: number, tiempos: (number | null)[]): Schema['CapitalHistoria'] => {
  const futuros = tiempos.map(futuro);
  const ruinas = futuros.filter((f) => f.ruina).length;
  return {
    capital: u,
    ruinas,
    probabilidad_ruina: ruinas / futuros.length,
    ic_inferior: 0,
    ic_superior: 1,
    futuros,
  };
};

/** Barrido sintético pequeño: 3 capitales × 6 futuros × 2 políticas, horizonte 5 años. */
const sweep = {
  id: 'h1',
  estado: 'disponible',
  clasificacion: 'didactico',
  semilla: 12345,
  horizonte: 5,
  replicas: 6,
  advertencias: [],
  resultados: {
    capitales: [0, 10000, 20000],
    umbral_ruina: 0.05,
    nivel_confianza: 0.95,
    emparejamiento: 'crn',
    segundos: 0.1,
    politicas: [
      {
        politica: 'fija',
        capital_optimo: null,
        capitales: [
          capital(0, [0.1, 0.2, 0.3, 0.4, 0.6, null]),
          capital(10000, [0.2, 0.9, null, null, 3.1, null]),
          capital(20000, [0.3, null, 1.2, null, 4.8, null]),
        ],
      },
      {
        politica: 'variable',
        capital_optimo: 20000,
        capitales: [
          capital(0, [0.1, null, null, null, null, null]),
          capital(10000, [null, null, 2.5, null, null, null]),
          capital(20000, [null, null, null, null, null, null]),
        ],
      },
    ],
  },
};

function mockFetch(response: () => Response) {
  const fetchMock = vi.fn(async () => response());
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

const ok = () => new Response(JSON.stringify(sweep), { status: 200 });

function renderStep(query: string) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[`/500-futuros${query}`]}>
        <StoryRoutes />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const cells = (container: HTMLElement) => Array.from(container.querySelectorAll('.mosaic i'));
const ruinedCells = (container: HTMLElement) =>
  cells(container).filter((c) => c.classList.contains('r'));

afterEach(() => vi.unstubAllGlobals());

describe('paso 2: 500 futuros', () => {
  it('pinta una celda por futuro y al final muestra las quiebras del motor', async () => {
    const fetchMock = mockFetch(ok);
    const user = userEvent.setup();
    const { container } = renderStep('?prima=fija&capital=20000');
    expect(await screen.findByText('0 de 6 quiebran')).toBeVisible();
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/v1/historia/barrido',
      expect.objectContaining({ method: 'POST' }),
    );
    expect(cells(container)).toHaveLength(6);
    expect(ruinedCells(container)).toHaveLength(0);
    await user.click(screen.getByRole('button', { name: 'Ver el final ⏭' }));
    expect(screen.getByText('3 de 6 quiebran')).toBeVisible();
    expect(screen.getByText('50,0 %')).toBeInTheDocument();
    expect(ruinedCells(container)).toHaveLength(3);
    expect(screen.getByText('Año 5,0 de 5')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Ver el final ⏭' })).toBeDisabled();
  });

  it('a mitad de la reproducción solo marca los futuros que ya quebraron', async () => {
    mockFetch(ok);
    const user = userEvent.setup();
    const { container } = renderStep('?prima=fija&capital=20000');
    await screen.findByText('0 de 6 quiebran');
    const next = screen.getByRole('button', { name: 'Avanzar medio año' });
    await user.click(next);
    expect(screen.getByText('Año 0,5 de 5')).toBeInTheDocument();
    expect(ruinedCells(container)).toEqual([cells(container)[0]]);
    await user.click(next);
    await user.click(next);
    expect(screen.getByText('2 de 6 quiebran')).toBeVisible();
    expect(ruinedCells(container)).toEqual([cells(container)[0], cells(container)[2]]);
    await user.click(screen.getByRole('button', { name: 'Retroceder medio año' }));
    expect(screen.getByText('Año 1,0 de 5')).toBeInTheDocument();
    expect(ruinedCells(container)).toEqual([cells(container)[0]]);
  });

  it('un capital fuera de la grilla usa el capital calculado de abajo', async () => {
    mockFetch(ok);
    const user = userEvent.setup();
    const { container } = renderStep('?prima=fija&capital=19999');
    expect(await screen.findByText(/Se muestran los 6 futuros de \$10\.000/)).toBeVisible();
    await user.click(screen.getByRole('button', { name: 'Ver el final ⏭' }));
    expect(screen.getByText('3 de 6 quiebran')).toBeVisible();
    expect(ruinedCells(container)).toEqual([0, 1, 4].map((i) => cells(container)[i]));
  });

  it('usa la política del escenario', async () => {
    mockFetch(ok);
    const user = userEvent.setup();
    renderStep('?prima=variable&capital=10000');
    await screen.findByText('0 de 6 quiebran');
    expect(screen.queryByText(/Se muestran los/)).toBeNull();
    await user.click(screen.getByRole('button', { name: 'Ver el final ⏭' }));
    expect(screen.getByText('1 de 6 quiebran')).toBeVisible();
  });

  it('guardar otro escenario cambia los datos y reinicia la reproducción', async () => {
    mockFetch(ok);
    const user = userEvent.setup();
    renderStep('?prima=fija&capital=20000');
    await screen.findByText('0 de 6 quiebran');
    await user.click(screen.getByRole('button', { name: 'Ver el final ⏭' }));
    expect(screen.getByText('3 de 6 quiebran')).toBeVisible();
    await user.click(screen.getByRole('radio', { name: 'Variable' }));
    await user.click(screen.getByRole('button', { name: 'Guardar cambios' }));
    expect(screen.getByText('Año 0,0 de 5')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Ver el final ⏭' }));
    expect(screen.getByText('0 de 6 quiebran')).toBeVisible();
  });

  it('muestra un mensaje en español si la API falla', async () => {
    mockFetch(
      () =>
        new Response(
          JSON.stringify({ estado: 'error', mensaje: 'El motor no respondió.', detalles: [] }),
          { status: 500 },
        ),
    );
    renderStep('?prima=fija&capital=20000');
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'No se pudieron cargar los 500 futuros. El motor no respondió.',
    );
    expect(screen.getByRole('button', { name: 'Ver el final ⏭' })).toBeDisabled();
  });

  it('mientras carga lo dice dentro de la escena', () => {
    mockFetch(ok);
    renderStep('?prima=fija&capital=20000');
    expect(screen.getByText(/Simulando los futuros con el motor/)).toBeInTheDocument();
  });
});
