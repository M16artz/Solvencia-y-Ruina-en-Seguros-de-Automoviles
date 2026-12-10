import { lazy, Suspense } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import { StoryRoutes } from '../features/historia/StoryRoutes';
import { modules } from './modules';

const LabApp = lazy(() => import('./App'));
const LAB = '/laboratorio';

/** La historia guiada es la app principal; el laboratorio técnico vive bajo /laboratorio. */
export default function Root() {
  return (
    <Routes>
      <Route
        path={`${LAB}/*`}
        element={
          <Suspense fallback={null}>
            <LabApp />
          </Suspense>
        }
      />
      {/* Enlaces internos del laboratorio que aún apuntan a la ruta anterior. */}
      {modules.slice(1).map((m) => (
        <Route
          key={m.path}
          path={m.path.slice(LAB.length)}
          element={<Navigate to={m.path} replace />}
        />
      ))}
      <Route path="*" element={<StoryRoutes />} />
    </Routes>
  );
}
