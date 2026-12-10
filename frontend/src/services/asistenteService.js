const API_BASE = (import.meta.env.VITE_BACKEND_API_HOST || '/api/').replace(/\/?$/, '/');

export const preguntarAsistente = async (pregunta, { signal, onEvento, historial = [] }) => {
    const res = await fetch(`${API_BASE}asistente/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pregunta, historial }),
        signal,
    });
    if (res.status === 503) throw new Error('El asistente no está disponible');
    if (!res.ok || !res.body) throw new Error('No se pudo consultar al asistente');

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let pendiente = '';
    const emitir = (linea) => {
        if (!linea.trim()) return;
        try {
            onEvento(JSON.parse(linea));
        } catch { /* linea invalida */ }
    };

    for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        pendiente += decoder.decode(value, { stream: true });
        const lineas = pendiente.split('\n');
        pendiente = lineas.pop();
        lineas.forEach(emitir);
    }
    emitir(pendiente + decoder.decode());
};

export const valorarRespuesta = async (idConsulta, valor) => {
    const res = await fetch(`${API_BASE}asistente/valoracion`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id_consulta: idConsulta, valor }),
    });
    if (!res.ok) throw new Error('No se pudo guardar la valoración');
};
