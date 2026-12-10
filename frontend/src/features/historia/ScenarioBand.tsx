import { useId, useState, type ReactNode } from 'react';
import { formatThousands, parseMoney, type Prima, type Scenario } from './scenario';

export interface ScenarioBandProps {
  /** Escenario aplicado (el de la URL). */
  scenario: Scenario;
  onSave: (s: Scenario) => void;
  /** 'readonly' muestra `primaReadonlyText` en lugar del selector; 'hidden' lo omite. */
  primaMode?: 'editable' | 'readonly' | 'hidden';
  primaReadonlyText?: string;
  /** Contenido de la casilla Futuro (etiqueta, número y botón), lo pone cada pantalla. */
  futuro?: ReactNode;
}

const same = (a: Scenario | null, b: Scenario) =>
  !!a && a.capital === b.capital && a.prima === b.prima;

/** Banda "Tu escenario": capital tipeado y prima; solo se aplican al guardar. */
export function ScenarioBand({
  scenario,
  onSave,
  primaMode = 'editable',
  primaReadonlyText,
  futuro,
}: ScenarioBandProps) {
  const id = useId();
  const [applied, setApplied] = useState(scenario);
  const [text, setText] = useState(() => formatThousands(scenario.capital));
  const [prima, setPrima] = useState<Prima>(scenario.prima);
  const [showError, setShowError] = useState(false);
  const [savedFor, setSavedFor] = useState<Scenario | null>(null);

  // El escenario cambió desde fuera (otra URL): se descarta el borrador.
  if (!same(applied, scenario)) {
    setApplied(scenario);
    setText(formatThousands(scenario.capital));
    setPrima(scenario.prima);
    setShowError(false);
  }

  const parsed = parseMoney(text);
  const error = 'error' in parsed ? parsed.error : null;
  const draft: Scenario | null = error
    ? null
    : { capital: (parsed as { value: number }).value, prima };
  const dirty = !!draft && !same(draft, scenario);
  const bad = !!error && showError;

  function save() {
    if (!draft) {
      setShowError(true);
      return;
    }
    setText(formatThousands(draft.capital));
    if (!dirty) return;
    setSavedFor(draft);
    onSave(draft);
  }

  let message = 'Entre $0 y $110.000';
  let messageClass = 'msg';
  if (bad) [message, messageClass] = [error, 'msg err'];
  else if (dirty) [message, messageClass] = ['Cambios sin guardar', 'msg pending'];
  else if (same(savedFor, scenario))
    [message, messageClass] = ['Cambios guardados: simulando de nuevo', 'msg saved'];

  return (
    <section className="datos" aria-label="Tu escenario: con qué datos se simula">
      <div className="head">
        <h2>Tu escenario</h2>
        <p className={messageClass} id={`${id}-msg`} aria-live="polite">
          {message}
        </p>
      </div>
      <div className="row">
        <label className="lbl" htmlFor={`${id}-cap`}>
          Dinero inicial
        </label>
        <div className={`money-input${bad ? ' invalid' : ''}`}>
          <span aria-hidden="true">$</span>
          <input
            id={`${id}-cap`}
            type="text"
            inputMode="numeric"
            autoComplete="off"
            spellCheck={false}
            aria-describedby={`${id}-msg`}
            aria-invalid={bad || undefined}
            value={text}
            onChange={(e) => {
              setText(e.target.value);
              setSavedFor(null);
              if (!('error' in parseMoney(e.target.value))) setShowError(false);
            }}
            onBlur={() => {
              if (draft) setText(formatThousands(draft.capital));
              else setShowError(true);
            }}
            onKeyDown={(e) => {
              if (e.key === 'Enter') {
                e.preventDefault();
                save();
              }
            }}
          />
        </div>
        {primaMode === 'editable' && (
          <fieldset>
            <legend>Prima</legend>
            <div className="chips sm">
              {(['fija', 'variable'] as const).map((p) => (
                <label key={p}>
                  <input
                    type="radio"
                    name={`${id}-prima`}
                    value={p}
                    checked={prima === p}
                    onChange={() => {
                      setPrima(p);
                      setSavedFor(null);
                    }}
                  />
                  <span>{p === 'fija' ? 'Fija' : 'Variable'}</span>
                </label>
              ))}
            </div>
          </fieldset>
        )}
        {primaMode === 'readonly' && (
          <>
            <span className="lbl">Prima</span>
            <span className="static">
              {primaReadonlyText ?? (scenario.prima === 'fija' ? 'Fija' : 'Variable')}
            </span>
          </>
        )}
        {futuro && <span className="futuro">{futuro}</span>}
        <button type="button" className="btn save" disabled={!dirty} onClick={save}>
          {dirty ? 'Guardar cambios' : '✓ Guardado'}
        </button>
      </div>
    </section>
  );
}
