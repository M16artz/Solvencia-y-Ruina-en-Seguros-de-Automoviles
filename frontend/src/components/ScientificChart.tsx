import { useEffect, useRef, useState } from 'react';
import type { Data, Layout } from 'plotly.js-dist-min';
import { DataTable } from './ui';

export const colors = {
  fixed: '#00E5DB',
  variable: '#D7FF00',
  danger: '#FF4757',
  text: '#F2F3F0',
  muted: '#969C9F',
  panel: '#232629',
};
let loaded: typeof import('plotly.js-dist-min') | undefined;
let pending: Promise<typeof import('plotly.js-dist-min')> | undefined;
const plotly = () =>
  (pending ??= import('plotly.js-dist-min').then((module) => {
    loaded = module;
    return module;
  }));

export default function ScientificChart({
  data,
  title,
  xLabel,
  yLabel,
  layout = {},
  table,
  height = 360,
}: {
  data: Data[];
  title: string;
  xLabel: string;
  yLabel: string;
  layout?: Partial<Layout>;
  height?: number;
  table?: { headers: string[]; rows: (string | number)[][] };
}) {
  const element = useRef<HTMLDivElement>(null);
  const [failure, setFailure] = useState('');
  useEffect(() => {
    const node = element.current;
    if (!node) return;
    const resize = new ResizeObserver(() => {
      if (loaded && node.isConnected && node.querySelector('.main-svg'))
        void loaded.default.Plots.resize(node);
    });
    resize.observe(node);
    return () => {
      resize.disconnect();
      loaded?.default.purge(node);
    };
  }, []);
  useEffect(() => {
    let active = true;
    const node = element.current;
    if (!node) return;
    void plotly()
      .then(async (module) => {
        if (!active) return;
        const p = module.default;
        await p.react(
          node,
          data,
          {
            autosize: true,
            height,
            paper_bgcolor: 'transparent',
            plot_bgcolor: 'transparent',
            font: { family: 'Barlow, sans-serif', color: colors.text, size: 14 },
            margin: { l: 70, r: 24, b: 64, t: 30 },
            xaxis: {
              title: { text: xLabel },
              gridcolor: '#3a3e41',
              zerolinecolor: '#777',
              automargin: true,
            },
            yaxis: {
              title: { text: yLabel },
              gridcolor: '#3a3e41',
              zerolinecolor: colors.danger,
              automargin: true,
            },
            legend: { orientation: 'h', y: 1.13 },
            uirevision: title,
            ...layout,
          },
          {
            responsive: true,
            displaylogo: false,
            scrollZoom: false,
            toImageButtonOptions: { filename: 'actuaria-lab', format: 'png', scale: 2 },
            modeBarButtonsToRemove: ['lasso2d', 'select2d'],
          },
        );
      })
      .catch(() => {
        if (active)
          setFailure(
            'No se pudo dibujar la gráfica. Consulta los datos y vuelve a abrir el módulo.',
          );
      });
    return () => {
      active = false;
    };
  }, [data, height, layout, title, xLabel, yLabel]);
  return (
    <figure className="scientific-chart">
      <figcaption>{title}</figcaption>
      {failure && <p role="alert">{failure}</p>}
      <div
        className="plot"
        ref={element}
        role="img"
        aria-label={`${title}. Eje horizontal: ${xLabel}. Eje vertical: ${yLabel}. ${table ? 'Datos en la tabla desplegable.' : 'Consulta las tablas de datos y el JSON del experimento.'}`}
      />
      {table && (
        <details>
          <summary>Consultar datos de la gráfica</summary>
          <DataTable caption={title} {...table} />
        </details>
      )}
    </figure>
  );
}
