import { useState, useRef, useCallback, useEffect } from 'react';
import { preguntarAsistente } from '@services/asistenteService';
import { fetchShare } from '@services/shareService';
import { useShareDeserializer } from '@pages/maps/hooks/useShareDeserializer';
import { useShareSerializer } from '@pages/maps/hooks/useShareSerializer';

const ESTADO_INICIAL = { pasos: [], texto: '', url: '', fuentes: [], error: '', activo: false, aplicado: false };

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
    const [estado, setEstado] = useState(ESTADO_INICIAL);
    const abortRef = useRef(null);
    const previoRef = useRef(null);
    const deserialize = useShareDeserializer();
    const serialize = useShareSerializer();

    const cancelar = useCallback(() => {
        abortRef.current?.abort();
        abortRef.current = null;
    }, []);

    const salir = useCallback(() => {
        cancelar();
        previoRef.current = null;
        setEstado(ESTADO_INICIAL);
    }, [cancelar]);

    useEffect(() => cancelar, [cancelar]);

    const aplicarMapa = useCallback(async (id) => {
        const envelope = await fetchShare(id);
        if (!envelope) throw new Error('No se encontró el mapa');
        if (!previoRef.current) previoRef.current = serialize('single');
        if (!deserialize(envelope)) throw new Error('No se pudo aplicar el mapa');
        setEstado(e => ({ ...e, aplicado: true }));
    }, [deserialize, serialize]);

    const preguntar = useCallback(async (pregunta) => {
        cancelar();
        const controlador = new AbortController();
        abortRef.current = controlador;
        setEstado({ ...ESTADO_INICIAL, activo: true });
        const pendientes = [];
        const manejar = (evento) => {
            if (evento.tipo === 'paso') {
                setEstado(e => ({ ...e, pasos: actualizarPaso(e.pasos, evento) }));
            } else if (evento.tipo === 'mapa') {
                setEstado(e => ({ ...e, url: evento.url }));
                pendientes.push(aplicarMapa(evento.id));
            } else if (evento.tipo === 'fuente') {
                setEstado(e => ({ ...e, fuentes: [...e.fuentes, evento] }));
            } else if (evento.tipo === 'texto') {
                setEstado(e => ({ ...e, texto: e.texto + evento.contenido }));
            } else if (evento.tipo === 'error') {
                setEstado(e => ({ ...e, error: evento.mensaje }));
            }
        };
        try {
            await preguntarAsistente(pregunta, { signal: controlador.signal, onEvento: manejar });
            await Promise.all(pendientes);
        } catch (err) {
            if (controlador.signal.aborted) return;
            setEstado(e => ({ ...e, error: err.message }));
        }
        if (!controlador.signal.aborted) setEstado(e => ({ ...e, activo: false }));
    }, [cancelar, aplicarMapa]);

    const deshacer = useCallback(() => {
        if (!previoRef.current) return;
        deserialize(previoRef.current);
        previoRef.current = null;
        setEstado(e => ({ ...e, aplicado: false }));
    }, [deserialize]);

    return { ...estado, preguntar, salir, deshacer };
};
