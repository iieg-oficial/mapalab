import { useSyncExternalStore } from 'react';

export const LLAVE_CONVERSACION = 'mapalab:asistente:conversacion';
export const MAXIMO_INTERCAMBIOS = 30;

const oyentes = new Set();

const texto = (valor) => (typeof valor === 'string' ? valor : '');

const limpiarPaso = (paso) => ({
    tool: texto(paso?.tool),
    etiqueta: texto(paso?.etiqueta),
    estado: paso?.estado === 'inicio' ? 'error' : texto(paso?.estado),
});

const limpiarFuente = (f) => ({
    id: f?.id ?? '',
    capa: texto(f?.capa),
    municipio: texto(f?.municipio),
    year: f?.year ?? '',
    conteo: Number(f?.conteo) || 0,
});

const textos = (valor) => (Array.isArray(valor) ? valor.filter(v => typeof v === 'string') : []);

export const limpiarContexto = (c) => {
    if (!c || typeof c !== 'object' || Array.isArray(c)) return null;
    const contexto = { capas: textos(c.capas), municipio: texto(c.municipio), year: textos(c.year) };
    const vacio = !contexto.capas.length && !contexto.municipio && !contexto.year.length;
    return vacio ? null : contexto;
};

const ID_CONSULTA = /^[0-9a-f]{16}$/;

const limpiarIdConsulta = (valor) => (typeof valor === 'string' && ID_CONSULTA.test(valor) ? valor : '');

const limpiarValoracion = (valor) => (valor === 1 || valor === -1 ? valor : 0);

const limpiarIntercambio = (i) => ({
    id: Number(i.id),
    pregunta: texto(i.pregunta),
    pasos: Array.isArray(i.pasos) ? i.pasos.map(limpiarPaso) : [],
    texto: texto(i.texto),
    url: texto(i.url),
    fuentes: Array.isArray(i.fuentes) ? i.fuentes.map(limpiarFuente) : [],
    error: texto(i.error),
    contexto: limpiarContexto(i.contexto),
    idConsulta: limpiarIdConsulta(i.idConsulta),
    valoracion: limpiarValoracion(i.valoracion),
    activo: false,
    aplicado: false,
});

const valido = (i) => i && typeof i === 'object' && Number.isFinite(Number(i.id)) && typeof i.pregunta === 'string';

export const leerConversacion = () => {
    try {
        const crudo = JSON.parse(localStorage.getItem(LLAVE_CONVERSACION));
        if (!Array.isArray(crudo)) return [];
        return crudo.filter(valido).slice(-MAXIMO_INTERCAMBIOS).map(limpiarIntercambio);
    } catch {
        return [];
    }
};

let hayGuardada = leerConversacion().length > 0;

const avisar = (valor) => {
    if (valor === hayGuardada) return;
    hayGuardada = valor;
    oyentes.forEach(oyente => oyente());
};

const quitar = () => {
    try {
        localStorage.removeItem(LLAVE_CONVERSACION);
        return true;
    } catch {
        return false;
    }
};

export const borrarConversacion = () => {
    quitar();
    avisar(false);
};

export const guardarConversacion = (intercambios) => {
    const terminados = intercambios.filter(i => !i.activo).slice(-MAXIMO_INTERCAMBIOS).map(limpiarIntercambio);
    if (terminados.length === 0) {
        borrarConversacion();
        return;
    }
    try {
        localStorage.setItem(LLAVE_CONVERSACION, JSON.stringify(terminados));
        avisar(true);
    } catch {
        avisar(false);
    }
};

const suscribir = (oyente) => {
    oyentes.add(oyente);
    return () => oyentes.delete(oyente);
};

export const useHayConversacionGuardada = () => useSyncExternalStore(suscribir, () => hayGuardada);
