import { Navigate, Route, Routes } from 'react-router-dom';
import UnFuturoPosible from './UnFuturoPosible';
import QuinientosFuturos from './QuinientosFuturos';
import CuantoCapital from './CuantoCapital';
import FijaOVariable from './FijaOVariable';

/** Rutas de la historia guiada: `/` es el paso 1. */
export function StoryRoutes() {
  return (
    <Routes>
      <Route index element={<UnFuturoPosible />} />
      <Route path="500-futuros" element={<QuinientosFuturos />} />
      <Route path="cuanto-capital" element={<CuantoCapital />} />
      <Route path="fija-o-variable" element={<FijaOVariable />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
