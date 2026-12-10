import { afterEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { api, ApiError, type Schema, type StoryFutures } from '../src/api/client';
import UnFuturoPosible from '../src/features/historia/UnFuturoPosible';

type Evento = Schema['Evento'];

function evento(e: Partial<Evento> & Pick<Evento, 'tiempo' | 'evento' | 'reserva'>): Evento {
  return {
    tasa_prima: 72000,
    reserva_anterior: e.reserva,
    monto: 0,
    tasa_aplicada: 72000,
    primas_acumuladas: 0,
    siniestros_acumulados: 0,
    cantidad_siniestros: 0,
    capital_minimo: 0,
    tiempo_ruina: null,
    ...e,
  };
}

function respuesta(eventos: Evento[], tiempoRuina: number | null): StoryFutures {
  const ultimo = eventos[eventos.length - 1];
  return {
    id: 'x',
    estado: 'disponible',
    clasificacion: 'didactico',
    semilla: 12345,
    horizonte: 5,
    replicas: 1,
    unidades: {},
    procedencia: 'test',
    commit: null,
    cambios_locales: null,
    fecha: null,
    advertencias: [],
    resultados: {
      capital: 20000,
      capital_malla: 20000,
      indice_malla: 2,
      emparejamiento: 'flujos',
      futuros: [
        {
          replica: 0,
          politica: 'fija',
          ruina: tiempoRuina !== null,
          tiempo_ruina: tiempoRuina,
          capital_final: ultimo.reserva,
          primas_por_anio: [72000],
          eventos,
        },
      ],
    },
  } as unknown as StoryFutures;
}

// Futuro que aguanta: tres choques y un cambio de año entre medio.
const aguanta = respuesta(
  [
    evento({ tiempo: 0, evento: 'inicio', reserva: 20000 }),
    evento({ tiempo: 0.4, evento: 'siniestro', reserva_anterior: 48800, monto: 3125.4, reserva: 45674.6, siniestros_acumulados: 3125.4, cantidad_siniestros: 1 }),
    evento({ tiempo: 0.9, evento: 'siniestro', reserva_anterior: 81674.6, monto: 7012.2, reserva: 74662.4, siniestros_acumulados: 10137.6, cantidad_siniestros: 2 }),
    evento({ tiempo: 1, evento: 'cambio_anio', reserva: 81862.4, siniestros_acumulados: 10137.6, cantidad_siniestros: 2 }),
    evento({ tiempo: 3.2, evento: 'siniestro', reserva_anterior: 240262.4, monto: 1500, reserva: 238762.4, siniestros_acumulados: 11637.6, cantidad_siniestros: 3 }),
    evento({ tiempo: 5, evento: 'fin', reserva: 368362.4, siniestros_acumulados: 11637.6, cantidad_siniestros: 3 }),
  ],
  null,
);

// Futuro que quiebra en el segundo choque; el motor sigue registrando después.
const quiebra = respuesta(
  [
    evento({ tiempo: 0, evento: 'inicio', reserva: 0 }),
    evento({ tiempo: 0.1, evento: 'siniestro', reserva_anterior: 7200, monto: 2000, reserva: 5200, siniestros_acumulados: 2000, cantidad_siniestros: 1 }),
    evento({ tiempo: 0.2, evento: 'siniestro', reserva_anterior: 12400, monto: 15400, reserva: -3000, siniestros_acumulados: 17400, cantidad_siniestros: 2, tiempo_ruina: 0.2 }),
    evento({ tiempo: 0.7, evento: 'siniestro', reserva_anterior: 33000, monto: 1000, reserva: 32000, siniestros_acumulados: 18400, cantidad_siniestros: 3, tiempo_ruina: 0.2 }),
    evento({ tiempo: 5, evento: 'fin', reserva: 341600, siniestros_acumulados: 18400, cantidad_siniestros: 3, tiempo_ruina: 0.2 }),
  ],
  0.2,
);

function renderScreen() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={['/?prima=fija&capital=20000']}>
        <UnFuturoPosible />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

afterEach(() => vi.restoreAllMocks());

describe('paso 1: un futuro posible', () => {
  it('pide al motor un futuro del escenario y dibuja un choque por siniestro', async () => {
    const spy = vi.spyOn(api, 'historiaFuturos').mockResolvedValue(aguanta);
    const user = userEvent.setup();
    const { container } = renderScreen();
    await screen.findByText('Aún no hay reclamos.');
    await user.click(screen.getByRole('button', { name: 'Ver el final ⏭' }));
    expect(spy).toHaveBeenCalledWith(
      { semilla: 12345, capital: 20000, politicas: ['fija'], replicas: [0] },
      expect.anything(),
    );
    expect(container.querySelectorAll('.crash-mark')).toHaveLength(3);
    expect(screen.getByText('Año 5,0 de 5 · 3 choques')).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent('Aguanta los 5 años');
  });

  it('Siguiente choque muestra el monto y la caja que da el motor', async () => {
    vi.spyOn(api, 'historiaFuturos').mockResolvedValue(aguanta);
    const user = userEvent.setup();
    const { container } = renderScreen();
    await screen.findByText('Aún no hay reclamos.');
    const next = screen.getByRole('button', { name: 'Siguiente choque' });
    await user.click(next);
    expect(screen.getByText('$3.125')).toBeInTheDocument();
    expect(container.querySelector('.cash')).toHaveTextContent('$45.675');
    await user.click(next);
    expect(screen.getByText('$7.012')).toBeInTheDocument();
    expect(container.querySelector('.cash')).toHaveTextContent('$74.662');
    expect(screen.getByText('Año 0,9 de 5 · 2 choques')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Choque anterior' }));
    expect(container.querySelector('.cash')).toHaveTextContent('$45.675');
  });

  it('un futuro con quiebra termina en el choque de la quiebra', async () => {
    vi.spyOn(api, 'historiaFuturos').mockResolvedValue(quiebra);
    const user = userEvent.setup();
    const { container } = renderScreen();
    await screen.findByText('Aún no hay reclamos.');
    await user.click(screen.getByRole('button', { name: 'Ver el final ⏭' }));
    expect(screen.getByRole('status')).toHaveTextContent('Quiebra en el año 0,2');
    expect(container.querySelector('.cash')).toHaveTextContent('−$3.000');
    expect(container.querySelector('.cash')).toHaveClass('neg');
    expect(container.querySelectorAll('.crash-mark')).toHaveLength(2);
    expect(screen.getByRole('button', { name: 'Siguiente choque' })).toBeDisabled();
  });

  it('un error de la API se muestra en español dentro de la escena', async () => {
    vi.spyOn(api, 'historiaFuturos').mockRejectedValue(
      new ApiError(503, 'ocupado', 'El motor está ocupado.'),
    );
    renderScreen();
    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent('No se pudo simular este futuro. El motor está ocupado.');
    expect(screen.getByRole('button', { name: 'Siguiente choque' })).toBeDisabled();
  });

  it('mientras el motor responde, la escena lo dice', () => {
    vi.spyOn(api, 'historiaFuturos').mockReturnValue(new Promise(() => {}));
    renderScreen();
    expect(screen.getByText('Simulando este futuro en el motor…')).toBeInTheDocument();
  });
});
