"""Referencia OpenAPI local, sin CDN ni dependencias del frontend."""
HTML = """<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ACTUARIA LAB · API</title><style>
body{font:16px/1.6 system-ui,sans-serif;background:#17191b;color:#f2f3f0;max-width:1100px;margin:2rem auto;padding:1rem}
a{color:#00e5db}h1{border-bottom:5px solid #d7ff00;padding-bottom:1rem}details{border:1px solid #555c60;border-radius:6px;margin:1rem 0;padding:1rem}summary{cursor:pointer;overflow-wrap:anywhere}pre{overflow:auto;padding:1rem;background:#232629;font-size:14px}code{color:#d7ff00}:focus-visible{outline:3px solid #00e5db;outline-offset:4px}
</style></head><body><h1>ACTUARIA LAB · API v1</h1><p>Referencia local de los contratos HTTP. Funciona sin Internet. Las operaciones POST se ejecutan únicamente por solicitud explícita.</p>
<p><a href="/openapi.json">Descargar OpenAPI JSON</a> · <a href="/api/v1/health">Consultar salud</a> · <a href="/">Abrir laboratorio</a></p>
<p>Las capacidades pendientes responden 501; los resultados ausentes responden 503. Los errores incluyen estado, mensaje y detalles en español. Los experimentos didácticos no escriben archivos oficiales.</p>
<main id="reference" aria-live="polite">Cargando contrato local…</main><script>
fetch('/openapi.json').then(r=>r.json()).then(schema=>{
  const root=document.getElementById('reference');root.textContent='';
  for(const [path,operations] of Object.entries(schema.paths))for(const [method,operation] of Object.entries(operations)){
    const detail=document.createElement('details');const title=document.createElement('summary');
    title.textContent=method.toUpperCase()+' '+path+' — '+(operation.summary||'');detail.append(title);
    const text=document.createElement('p');text.textContent=operation.description||'Contratos y respuestas:';detail.append(text);
    const pre=document.createElement('pre');pre.textContent=JSON.stringify(operation,null,2);detail.append(pre);root.append(detail);
  }
  const detail=document.createElement('details'),title=document.createElement('summary'),pre=document.createElement('pre');
  title.textContent='Esquemas Pydantic de solicitudes y respuestas';pre.textContent=JSON.stringify(schema.components.schemas,null,2);detail.append(title,pre);root.append(detail);
}).catch(()=>{document.getElementById('reference').textContent='No se pudo cargar OpenAPI. Consulta el registro de la API.';});
</script></body></html>"""
