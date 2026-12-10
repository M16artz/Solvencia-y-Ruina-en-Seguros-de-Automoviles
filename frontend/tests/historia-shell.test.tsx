import { describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useState } from 'react';
import {
  formatThousands,
  parseMoney,
  parseScenario,
  scenarioQuery,
  type Scenario,
} from '../src/features/historia/scenario';
import { ScenarioBand } from '../src/features/historia/ScenarioBand';
import { PlaybackBar, type PlaybackBarProps } from '../src/features/historia/PlaybackBar';
import { StoryRoutes } from '../src/features/historia/StoryRoutes';

describe('dinero tipeado', () => {
  it('acepta enteros con o sin puntos de miles y prefijo $', () => {
    expect(parseMoney('25000')).toEqual({ value: 25000 });
    expect(parseMoney('25.000')).toEqual({ value: 25000 });
    expect(parseMoney(' $ 110.000 ')).toEqual({ value: 110000 });
    expect(parseMoney('0')).toEqual({ value: 0 });
  });
  it('rechaza centavos, letras y signos con mensaje en español', () => {
    const msg = 'Usa solo números, sin centavos (por ejemplo 25.000).';
    for (const raw of ['25,50', '2.5', 'abc', '-100', '25.00'])
      expect(parseMoney(raw)).toEqual({ error: msg });
  });
  it('rechaza montos sobre el máximo y vacíos', () => {
    expect(parseMoney('110001')).toEqual({ error: 'El máximo es $110.000.' });
    expect(parseMoney('200.000')).toEqual({ error: 'El máximo es $110.000.' });
    expect(parseMoney('  ')).toEqual({ error: 'Escribe un monto, por ejemplo 25.000.' });
  });
  it('formatea miles con punto', () => {
    expect(formatThousands(0)).toBe('0');
    expect(formatThousands(1000)).toBe('1.000');
    expect(formatThousands(110000)).toBe('110.000');
  });
});

describe('escenario en la URL', () => {
  const parse = (q: string) => parseScenario(new URLSearchParams(q));
  it('lee prima y capital válidos', () => {
    expect(parse('prima=variable&capital=35000')).toEqual({ prima: 'variable', capital: 35000 });
    expect(parse('prima=fija&capital=0')).toEqual({ prima: 'fija', capital: 0 });
  });
  it('vuelve a fija y 20.000 con valores inválidos o ausentes', () => {
    expect(parse('')).toEqual({ prima: 'fija', capital: 20000 });
    for (const q of [
      'prima=otra&capital=-1',
      'prima=FIJA&capital=110001',
      'capital=2.5',
      'capital=abc',
      'capital=',
    ])
      expect(parse(q)).toEqual({ prima: 'fija', capital: 20000 });
  });
  it('serializa la query que viaja entre pasos', () => {
    expect(scenarioQuery({ prima: 'variable', capital: 30000 })).toBe(
      '?prima=variable&capital=30000',
    );
  });
});

function Band(props: { initial?: Scenario; onSave?: (s: Scenario) => void; readOnly?: boolean }) {
  const [scenario, setScenario] = useState<Scenario>(
    props.initial ?? { prima: 'fija', capital: 20000 },
  );
  return (
    <ScenarioBand
      scenario={scenario}
      primaMode={props.readOnly ? 'readonly' : 'editable'}
      primaReadonlyText="las dos, comparadas"
      onSave={(s) => {
        props.onSave?.(s);
        setScenario(s);
      }}
    />
  );
}

describe('banda Tu escenario', () => {
  it('muestra el escenario aplicado sin cambios pendientes', () => {
    render(<Band />);
    expect(screen.getByRole('textbox', { name: 'Dinero inicial' })).toHaveValue('20.000');
    expect(screen.getByRole('radio', { name: 'Fija' })).toBeChecked();
    expect(screen.getByRole('button', { name: '✓ Guardado' })).toBeDisabled();
    expect(screen.getByText('Entre $0 y $110.000')).toBeVisible();
  });
  it('habilita Guardar cambios con edición válida y guarda con el botón', async () => {
    const onSave = vi.fn();
    const user = userEvent.setup();
    render(<Band onSave={onSave} />);
    const input = screen.getByRole('textbox', { name: 'Dinero inicial' });
    await user.clear(input);
    await user.type(input, '25000');
    expect(screen.getByText('Cambios sin guardar')).toBeVisible();
    await user.tab();
    expect(input).toHaveValue('25.000');
    await user.click(screen.getByRole('button', { name: 'Guardar cambios' }));
    expect(onSave).toHaveBeenCalledWith({ prima: 'fija', capital: 25000 });
    expect(screen.getByRole('button', { name: '✓ Guardado' })).toBeDisabled();
    expect(screen.getByText('Cambios guardados: simulando de nuevo')).toBeVisible();
  });
  it('Enter guarda y el cambio de prima también queda pendiente', async () => {
    const onSave = vi.fn();
    const user = userEvent.setup();
    render(<Band onSave={onSave} />);
    await user.click(screen.getByRole('radio', { name: 'Variable' }));
    expect(screen.getByRole('button', { name: 'Guardar cambios' })).toBeEnabled();
    const input = screen.getByRole('textbox', { name: 'Dinero inicial' });
    await user.clear(input);
    await user.type(input, '40.000{Enter}');
    expect(onSave).toHaveBeenCalledWith({ prima: 'variable', capital: 40000 });
  });
  it('muestra errores en español y no permite guardar', async () => {
    const onSave = vi.fn();
    const user = userEvent.setup();
    render(<Band onSave={onSave} />);
    const input = screen.getByRole('textbox', { name: 'Dinero inicial' });
    await user.clear(input);
    await user.type(input, '25,5');
    await user.tab();
    expect(screen.getByText('Usa solo números, sin centavos (por ejemplo 25.000).')).toBeVisible();
    expect(input).toHaveAttribute('aria-invalid', 'true');
    expect(screen.getByRole('button', { name: '✓ Guardado' })).toBeDisabled();
    await user.clear(input);
    await user.type(input, '120000{Enter}');
    expect(screen.getByText('El máximo es $110.000.')).toBeVisible();
    expect(onSave).not.toHaveBeenCalled();
  });
  it('muestra la prima como texto cuando la pantalla la fija', () => {
    render(<Band readOnly />);
    expect(screen.queryByRole('radio')).toBeNull();
    expect(screen.getByText('las dos, comparadas')).toBeVisible();
  });
});

/** El shell se prueba con la escena cargando: la API nunca responde. */
function renderStory(entry: string) {
  vi.spyOn(globalThis, 'fetch').mockReturnValue(new Promise(() => {}));
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={[entry]}>
        <StoryRoutes />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('pasos de la historia', () => {
  it('los enlaces llevan el escenario aplicado', () => {
    renderStory('/500-futuros?prima=variable&capital=30000');
    const q = '?prima=variable&capital=30000';
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      '¿Y si repetimos el futuro muchas veces?',
    );
    expect(screen.getByRole('link', { name: 'Anterior: Un futuro posible' })).toHaveAttribute(
      'href',
      `/${q}`,
    );
    expect(screen.getByRole('link', { name: 'Siguiente: ¿Cuánto capital?' })).toHaveAttribute(
      'href',
      `/cuanto-capital${q}`,
    );
    const steps = screen.getByRole('navigation', { name: 'Secciones de la historia' });
    const links = Array.from(steps.querySelectorAll('a'));
    expect(links.map((a) => a.getAttribute('href'))).toEqual([
      `/${q}`,
      `/500-futuros${q}`,
      `/cuanto-capital${q}`,
      `/fija-o-variable${q}`,
    ]);
    expect(links[1]).toHaveAttribute('aria-current', 'step');
    expect(screen.getByRole('link', { name: 'Laboratorio técnico' })).toHaveAttribute(
      'href',
      '/laboratorio',
    );
  });
  it('un escenario inválido en la URL vuelve a fija y 20.000', () => {
    renderStory('/cuanto-capital?prima=otra&capital=999999');
    expect(screen.getByRole('textbox', { name: 'Dinero inicial' })).toHaveValue('20.000');
    expect(screen.getByRole('link', { name: 'Siguiente: ¿Fija o variable?' })).toHaveAttribute(
      'href',
      '/fija-o-variable?prima=fija&capital=20000',
    );
  });
  it('guardar actualiza la URL y los enlaces', async () => {
    const user = userEvent.setup();
    renderStory('/?prima=fija&capital=20000');
    expect(screen.getByRole('button', { name: '← Anterior' })).toBeDisabled();
    const input = screen.getByRole('textbox', { name: 'Dinero inicial' });
    await user.clear(input);
    await user.type(input, '50000');
    await user.click(screen.getByRole('radio', { name: 'Variable' }));
    // Sin guardar, los enlaces conservan el escenario aplicado.
    expect(screen.getByRole('link', { name: 'Siguiente: 500 futuros' })).toHaveAttribute(
      'href',
      '/500-futuros?prima=fija&capital=20000',
    );
    await user.click(screen.getByRole('button', { name: 'Guardar cambios' }));
    expect(screen.getByRole('link', { name: 'Siguiente: 500 futuros' })).toHaveAttribute(
      'href',
      '/500-futuros?prima=variable&capital=50000',
    );
  });
  it('el último paso vuelve al inicio y muestra la prima comparada', () => {
    renderStory('/fija-o-variable?prima=variable&capital=10000');
    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(
      '¿Qué forma de cobrar necesita menos capital?',
    );
    expect(screen.getByRole('link', { name: '↺ Volver al inicio' })).toHaveAttribute(
      'href',
      '/?prima=variable&capital=10000',
    );
    expect(screen.queryByRole('radio', { name: 'Fija' })).toBeNull();
    expect(screen.getByText('las dos, comparadas')).toBeVisible();
  });
});

function bar(overrides: Partial<PlaybackBarProps> = {}) {
  const props: PlaybackBarProps = {
    playing: false,
    playLabel: '▶ Ver los cinco años',
    onTogglePlay: vi.fn(),
    onRestart: vi.fn(),
    onPrev: vi.fn(),
    onNext: vi.fn(),
    onEnd: vi.fn(),
    prevLabel: '‹ Choque',
    nextLabel: 'Choque ›',
    prevAriaLabel: 'Choque anterior',
    nextAriaLabel: 'Siguiente choque',
    speed: 1,
    onSpeedChange: vi.fn(),
    progress: 0.5,
    progressLabel: 'Año 2,5 de 5 · 3 choques',
    atStart: false,
    atEnd: false,
    ...overrides,
  };
  render(<PlaybackBar {...props} />);
  return props;
}

describe('barra de reproducción', () => {
  it('cada control llama a su callback', async () => {
    const user = userEvent.setup();
    const p = bar();
    await user.click(screen.getByRole('button', { name: '▶ Ver los cinco años' }));
    await user.click(screen.getByRole('button', { name: '⏮ Desde el inicio' }));
    await user.click(screen.getByRole('button', { name: 'Choque anterior' }));
    await user.click(screen.getByRole('button', { name: 'Siguiente choque' }));
    await user.click(screen.getByRole('button', { name: 'Ver el final ⏭' }));
    await user.click(screen.getByRole('radio', { name: '2×' }));
    expect(p.onTogglePlay).toHaveBeenCalledTimes(1);
    expect(p.onRestart).toHaveBeenCalledTimes(1);
    expect(p.onPrev).toHaveBeenCalledTimes(1);
    expect(p.onNext).toHaveBeenCalledTimes(1);
    expect(p.onEnd).toHaveBeenCalledTimes(1);
    expect(p.onSpeedChange).toHaveBeenCalledWith(2);
    expect(screen.getByText('‹ Choque')).toBeVisible();
    expect(screen.getByText('Año 2,5 de 5 · 3 choques')).toBeInTheDocument();
  });
  it('muestra pausa mientras reproduce', () => {
    bar({ playing: true });
    expect(screen.getByRole('button', { name: '❚❚ Pausa' })).toBeEnabled();
  });
  it('deshabilita retroceso al inicio y avance al final', () => {
    bar({ atStart: true });
    expect(screen.getByRole('button', { name: '⏮ Desde el inicio' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Choque anterior' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Siguiente choque' })).toBeEnabled();
    cleanup();
    bar({ atEnd: true });
    expect(screen.getByRole('button', { name: 'Siguiente choque' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Ver el final ⏭' })).toBeDisabled();
    expect(screen.getByRole('button', { name: 'Choque anterior' })).toBeEnabled();
  });
  it('sin datos todo queda deshabilitado', () => {
    bar({ disabled: true });
    for (const b of screen.getAllByRole('button')) expect(b).toBeDisabled();
    for (const r of screen.getAllByRole('radio')) expect(r).toBeDisabled();
  });
});
