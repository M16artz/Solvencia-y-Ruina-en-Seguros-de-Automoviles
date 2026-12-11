import { afterEach, describe, expect, it, vi } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { api, ApiError, type Schema, type StoryFutures, type StorySweep } from '../src/api/client';
import FijaOVariable from '../src/features/historia/FijaOVariable';

type Resumen = Schema['FuturoResumen'];

const futuro = (ruina: boolean, tiempo: number | null, prima: number): Resumen => ({
  ruina,
  tiempo_ruina: tiempo,
  capital_final: ruina ? -500 : 90000,
  prima_media_anual: prima,
});

const punto = (capital: number, ruinas: number, psi: number, futuros: Resumen[]) => ({
  capital,
  ruinas,
  probabilidad_ruina: psi,
  ic_inferior: psi / 2,
  ic_superior: psi * 2,
  futuros,
});

// Datos sintéticos del motor. Los u* NO son los que daría recorrer ψ ≤ umbral en el navegador:
// fija tiene ψ 0,04 ≤ 0,05 en $10.000 pero el motor informa $20.000; variable tiene ψ 0,01 en $0
// pero el motor informa $10.000. Así la pantalla sólo puede mostrarlos si los lee de la API.
const SWEEP = {
  semilla: 12345,
  horizonte: 5,
  replicas: 500,
  resultados: {
    capitales: [0, 10000, 20000],
    umbral_ruina: 0.05,
    nivel_confianza: 0.95,
    emparejamiento: 'Mismos flujos para las dos políticas.',
    segundos: 1,
    politicas: [
      {
        politica: 'fija',
        capital_optimo: 20000,
        capitales: [
          punto(0, 250, 0.5, [futuro(true, 0.4, 70000), futuro(true, 1.2, 70000)]),
          punto(10000, 37, 0.074, [
            futuro(true, 1.5, 71111),
            futuro(false, null, 71111),
            futuro(true, 3.5, 71111),
          ]),
          punto(20000, 2, 0.004, [futuro(false, null, 72100), futuro(false, null, 72300)]),
        ],
      },
      {
        politica: 'variable',
        capital_optimo: 10000,
        capitales: [
          punto(0, 5, 0.01, [futuro(false, null, 80000), futuro(true, 2.5, 80000)]),
          punto(10000, 12, 0.024, [
            futuro(false, null, 83000),
            futuro(false, null, 83000),
            futuro(true, 4.5, 83000),
          ]),
          punto(20000, 1, 0.002, [futuro(false, null, 81000), futuro(false, null, 81000)]),
        ],
      },
    ],
  },
} as unknown as StorySweep;

const evento = (tiempo: number, reserva: number, anterior: number, nombre: string) =>
  ({ tiempo, reserva, reserva_anterior: anterior, evento: nombre }) as Schema['Evento'];

const FUTURES = {
  resultados: {
    capital: 10000,
    capital_malla: 10000,
    indice_malla: 1,
    emparejamiento: 'Mismos flujos para las dos políticas.',
    futuros: [
      {
        replica: 24,
        politica: 'fija',
        ruina: true,
        tiempo_ruina: 1.5,
        capital_final: -500,
        primas_por_anio: [72000, 72000, 72000, 72000, 72000],
        eventos: [
          evento(0, 10000, 10000, 'inicio'),
          evento(1, 82000, 82000, 'cambio_anio'),
          evento(1.5, -500, 118000, 'siniestro'),
        ],
      },
      {
        replica: 24,
        politica: 'variable',
        ruina: false,
        tiempo_ruina: null,
        capital_final: 30000,
        primas_por_anio: [61234, 98765, 87654, 76543, 65432],
        eventos: [evento(0, 10000, 10000, 'inicio'), evento(5, 30000, 30000, 'fin')],
      },
    ],
  },
} as unknown as StoryFutures;

function renderScreen(entry = '/fija-o-variable?prima=variable&capital=15000') {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[entry]}>
        <FijaOVariable />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

function mockApi() {
  const sweep = vi.spyOn(api, 'historiaBarrido').mockResolvedValue(SWEEP);
  const futures = vi.spyOn(api, 'historiaFuturos').mockResolvedValue(FUTURES);
  return { sweep, futures };
}

afterEach(() => vi.restoreAllMocks());

/** La barra existe desde el inicio; se usa cuando llegan los datos del motor. */
async function finalButton() {
  await screen.findByRole('region', { name: 'Prima fija' });
  return screen.getByRole('button', { name: 'Ver el final ⏭' });
}

describe('paso 4: ¿Fija o variable?', () => {
  it('al final cada prima muestra las quiebras y ψ del motor para el capital de la malla', async () => {
    const { futures } = mockApi();
    const user = userEvent.setup();
    renderScreen();
    await user.click(await finalButton());
    const fija = screen.getByRole('region', { name: 'Prima fija' });
    const variable = screen.getByRole('region', { name: 'Prima variable' });
    expect(within(fija).getByText('37 de 500 quiebran')).toBeInTheDocument();
    expect(within(fija).getByText(/7,4 %/)).toBeInTheDocument();
    expect(within(variable).getByText('12 de 500 quiebran')).toBeInTheDocument();
    expect(within(variable).getByText(/2,4 %/)).toBeInTheDocument();
    // El capital tipeado fuera de la malla usa el capital probado más cercano por debajo.
    expect(screen.getByText(/se usan los futuros de \$10\.000/)).toBeInTheDocument();
    expect(screen.getByText(/los mismos 500 futuros/)).toBeInTheDocument();
    expect(futures).toHaveBeenCalledWith(
      expect.objectContaining({ capital: 10000, politicas: ['fija', 'variable'] }),
      expect.anything(),
    );
    // La prima del escenario queda destacada.
    expect(within(variable).getByText('tu escenario')).toBeInTheDocument();
    expect(within(fija).queryByText('tu escenario')).toBeNull();
    expect(screen.getByText('Listo')).toBeInTheDocument();
  });

  it('cada prima muestra el capital mínimo que informa el motor', async () => {
    mockApi();
    const user = userEvent.setup();
    renderScreen();
    await user.click(await finalButton());
    const fija = screen.getByTestId('resultado-fija');
    const variable = screen.getByTestId('resultado-variable');
    expect(fija).toHaveTextContent('Necesita $20.000');
    expect(fija).toHaveTextContent('cobra $72.200/año');
    expect(variable).toHaveTextContent('Necesita $10.000');
    expect(variable).toHaveTextContent('cobra $83.000/año');
    expect(screen.getByRole('status')).toHaveTextContent(
      'La variable necesita $10.000 menos de capital, pero cobra $10.800 más por año.',
    );
  });

  it('el gráfico de primas dibuja la prima de cada año que devuelve el motor', async () => {
    mockApi();
    const user = userEvent.setup();
    renderScreen();
    await user.click(await finalButton());
    const chart = screen.getByRole('img', { name: /Prima cobrada cada año/ });
    const label = chart.getAttribute('aria-label') ?? '';
    expect(label).toContain('fija: $72.000, $72.000, $72.000, $72.000, $72.000');
    expect(label).toContain('variable: $61.234, $98.765, $87.654, $76.543, $65.432');
    expect(chart.querySelectorAll('polyline[data-politica]')).toHaveLength(2);
    expect(chart.querySelector('polyline[data-politica="variable"]')?.getAttribute('points')).not.toBe(
      '',
    );
  });

  it('la barra avanza y retrocede de verdad', async () => {
    mockApi();
    const user = userEvent.setup();
    renderScreen();
    await screen.findByRole('region', { name: 'Prima fija' });
    const next = screen.getByRole('button', { name: 'Paso siguiente: medio año o un capital' });
    expect(screen.getByRole('button', { name: '⏮ Desde el inicio' })).toBeDisabled();
    await user.click(next);
    expect(screen.getByText('Año 0,5 de 5')).toBeInTheDocument();
    await user.click(next);
    await user.click(next);
    // Año 1,5: la réplica 0 de la fija ya quebró; la variable todavía no.
    expect(within(screen.getByRole('region', { name: 'Prima fija' })).getByText(/1 de 500/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Paso anterior: medio año o un capital' }));
    expect(screen.getByText('Año 1 de 5')).toBeInTheDocument();
  });

  it('un error de la API se muestra en español dentro de la escena', async () => {
    vi.spyOn(api, 'historiaBarrido').mockRejectedValue(
      new ApiError(503, 'ocupado', 'Ya hay un experimento en ejecución.'),
    );
    vi.spyOn(api, 'historiaFuturos').mockResolvedValue(FUTURES);
    renderScreen();
    const scene = screen.getByRole('region', { name: 'Las dos primas con los mismos choques' });
    expect(await within(scene).findByRole('alert')).toHaveTextContent(
      'No se pudo simular: Ya hay un experimento en ejecución.',
    );
  });
});
