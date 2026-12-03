import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { NumberControl, Metric, Notice, Formula } from '../src/components/ui';
import { request, ApiError } from '../src/api/client';

describe('contratos visibles', () => {
  it('distingue cero, ausencia de observación y dato no disponible', () => {
    render(
      <>
        <Metric label="Cero" value="0" />
        <Metric label="Condicional" value="No observado" />
        <Metric label="Pendiente" value="No disponible" />
      </>,
    );
    expect(screen.getByText('0')).toBeVisible();
    expect(screen.getByText('No observado')).toBeVisible();
    expect(screen.getByText('No disponible')).toBeVisible();
  });
  it('utiliza roles de política que no activan la utilidad fixed de Tailwind', () => {
    const { container } = render(<Metric label="Reserva" value="0" tone="fixed" />);
    expect(container.firstChild).toHaveClass('tone-fixed');
    expect(container.firstChild).not.toHaveClass('fixed');
  });
  it('asocia etiqueta y unidad y protege parámetros', async () => {
    const change = vi.fn();
    render(
      <NumberControl
        label="Capital"
        unit="USD"
        value={0}
        onChange={change}
        min={0}
        max={1000}
        disabled
      />,
    );
    const field = screen.getByRole('spinbutton', { name: 'Capital (USD)' });
    expect(field).toBeDisabled();
    expect(field).toHaveAttribute('min', '0');
    await userEvent.tab();
    expect(field).not.toHaveFocus();
  });
  it('expone errores y fórmulas semánticas', () => {
    const { container } = render(
      <>
        <Notice error>La API no responde</Notice>
        <Formula tex="U(t)=u+ct" explanation="Reserva en USD" />
      </>,
    );
    expect(screen.getByRole('alert')).toHaveTextContent('La API no responde');
    expect(container.querySelector('math')).not.toBeNull();
    expect(container.querySelector('annotation')?.textContent).toBe('U(t)=u+ct');
  });
  it('conserva el mensaje español del backend', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 501,
        json: async () => ({ estado: 'pendiente', mensaje: 'Traza pendiente', detalles: [] }),
      }),
    );
    await expect(request('/distributions/gamma/trace', {})).rejects.toMatchObject({
      status: 501,
      state: 'pendiente',
      message: 'Traza pendiente',
    } as Partial<ApiError>);
    vi.unstubAllGlobals();
  });
});
