import { useState, useRef, useCallback, useEffect } from 'react';
import { preguntarAsistente, valorarRespuesta } from '@services/asistenteService';
import { fetchShare } from '@services/shareService';
import { useShareDeserializer } from '@pages/maps/hooks/useShareDeserializer';
import { useShareSerializer } from '@pages/maps/hooks/useShareSerializer';
import { historialPara } from '@pages/maps/hooks/historialAsistente';
import { borrarConversacion, guardarConversacion, leerConversacion, limpiarContexto } from '@pages/maps/hooks/conversacionAsistente';

const INTERCAMBIO_INICIAL = { pasos: [], texto: '', url: '', fuentes: [], error: '', activo: true, aplicado: false, contexto: null, idConsulta: '', valoracion: 0, cola: 0 };

const FORMATO = new Intl.NumberFormat('es-MX');

export const lineaFuente = ({ capa, municipio, year, conteo }) => {
    const partes = [capa, municipio, year].filter(Boolean).join(' · ');
    return `Fuente: ${partes} → ${FORMATO.format(conteo)}`;
};

const actualizarPaso = (pasos, evento) => {
    const indice = pasos.findLastIndex(p => p.tool === evento.tool && p.estado === 'inicio');
    if (evento.estado === 'inicio' || indice === -1) {
        return [...pasos, { tool: evento.tool, etiqueta: evento.etiqueta, estado: evento.estado }];
    }
    return pasos.map((p, i) => (i === indice ? { ...p, estado: evento.estado } : p));
};

export const useAsistente = () => {
    const [intercambios, setIntercambios] = useState(leerConversacion);
    const intercambiosRef = useRef(intercambios);
    const abortRef = useRef(null);
    const previosRef = useRef(new Map());
    const contadorRef = useRef(null);
    const guardadosRef = useRef(null);
    if (contadorRef.current === null) contadorRef.current = Math.max(0, ...intercambios.map(i => i.id));
    const deserialize = useShareDeserializer();
    const serialize = useShareSerializer();

    const cancelar = useCallback(() => {
        abortRef.current?.abort();
        abortRef.current = null;
    }, []);

    const limpiar = useCallback(() => {
        cancelar();
        previosRef.current.clear();
        guardadosRef.current = [];
        setIntercambios([]);
        borrarConversacion();
    }, [cancelar]);

    useEffect(() => cancelar, [cancelar]);

    useEffect(() => {
        intercambiosRef.current = intercambios;
    }, [intercambios]);

    useEffect(() => {
        const terminados = intercambios.filter(i => !i.activo);
        const previos = guardadosRef.current;
        const iguales = previos && previos.length === terminados.length && previos.every((i, n) => i === terminados[n]);
        if (iguales) return;
        guardadosRef.current = terminados;
        if (previos !== null || terminados.length > 0) guardarConversacion(terminados);
    }, [intercambios]);

    const actualizar = useCallback((id, cambio) => {
        setIntercambios(lista => lista.map(i => (i.id === id ? { ...i, ...cambio(i) } : i)));
    }, []);

    const aplicarMapa = useCallback(async (id, mapaId) => {
        const envelope = await fetchShare(mapaId);
        if (!envelope) throw new Error('No se encontró el mapa');
        previosRef.current.set(id, serialize('single'));
        if (!deserialize(envelope)) throw new Error('No se pudo aplicar el mapa');
        actualizar(id, () => ({ aplicado: true }));
    }, [deserialize, serialize, actualizar]);

    const preguntar = useCallback(async (pregunta) => {
        cancelar();
        const controlador = new AbortController();
        abortRef.current = controlador;
        contadorRef.current += 1;
        const id = contadorRef.current;
        const historial = historialPara(intercambiosRef.current);
        setIntercambios(lista => [...lista.map(i => ({ ...i, activo: false, cola: 0 })), { ...INTERCAMBIO_INICIAL, id, pregunta }]);
        const pendientes = [];
        let enCola = false;
        const manejar = (evento) => {
            if (evento.tipo === 'cola') {
                enCola = true;
                actualizar(id, () => ({ cola: evento.posicion }));
                return;
            }
            if (enCola) {
                enCola = false;
                actualizar(id, () => ({ cola: 0 }));
            }
            if (evento.tipo === 'consulta') {
                actualizar(id, () => ({ idConsulta: evento.id }));
            } else if (evento.tipo === 'paso') {
                actualizar(id, i => ({ pasos: actualizarPaso(i.pasos, evento) }));
            } else if (evento.tipo === 'mapa') {
                actualizar(id, () => ({ url: evento.url }));
                pendientes.push(aplicarMapa(id, evento.id));
            } else if (evento.tipo === 'fuente') {
                actualizar(id, i => ({ fuentes: [...i.fuentes, evento] }));
            } else if (evento.tipo === 'texto') {
                actualizar(id, i => ({ texto: i.texto + evento.contenido }));
            } else if (evento.tipo === 'contexto') {
                actualizar(id, () => ({ contexto: limpiarContexto(evento) }));
            } else if (evento.tipo === 'error') {
                actualizar(id, () => ({ error: evento.mensaje }));
            }
        };
        try {
            await preguntarAsistente(pregunta, { signal: controlador.signal, onEvento: manejar, historial });
            await Promise.all(pendientes);
        } catch (err) {
            if (controlador.signal.aborted) return;
            actualizar(id, () => ({ error: err.message }));
        }
        if (!controlador.signal.aborted) actualizar(id, () => ({ activo: false, cola: 0 }));
    }, [cancelar, aplicarMapa, actualizar]);

    const deshacer = useCallback((id) => {
        const previo = previosRef.current.get(id);
        if (!previo) return;
        deserialize(previo);
        previosRef.current.delete(id);
        actualizar(id, () => ({ aplicado: false }));
    }, [deserialize, actualizar]);

    const valorar = useCallback(async (id, valor) => {
        const intercambio = intercambiosRef.current.find(i => i.id === id);
        if (!intercambio?.idConsulta || intercambio.valoracion === valor) return;
        const anterior = intercambio.valoracion;
        intercambiosRef.current = intercambiosRef.current.map(i => (i.id === id ? { ...i, valoracion: valor } : i));
        actualizar(id, () => ({ valoracion: valor }));
        try {
            await valorarRespuesta(intercambio.idConsulta, valor);
        } catch {
            actualizar(id, i => (i.valoracion === valor ? { valoracion: anterior } : {}));
        }
    }, [actualizar]);

    const ocupado = intercambios.some(i => i.activo);

    return { intercambios, ocupado, preguntar, limpiar, deshacer, valorar };
};
