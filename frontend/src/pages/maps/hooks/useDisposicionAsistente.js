import { useEffect, useLayoutEffect, useState, useSyncExternalStore } from 'react';
import { espacioCapasStore } from '../helpers/espacioCapasStore';
import { DISPOSICION, resolverDisposicion } from '../helpers/asistenteDisposicion';

const VARIABLE_ALTO_PANEL = '--asistente-alto-capas';
const ARRIBA_POR_OMISION = 108;

export const useDisposicionAsistente = ({ contenedorRef, conversacion, habilitado, abajo }) => {
    const { minAlto, arriba, derecha } = useSyncExternalStore(espacioCapasStore.subscribe, espacioCapasStore.get);
    const [altoChat, setAltoChat] = useState(0);
    const [altoVentana, setAltoVentana] = useState(() => window.innerHeight);
    const [disposicion, setDisposicion] = useState(DISPOSICION.esquina);

    useEffect(() => {
        const alAjustar = () => setAltoVentana(window.innerHeight);
        window.addEventListener('resize', alAjustar);
        return () => window.removeEventListener('resize', alAjustar);
    }, []);

    useLayoutEffect(() => {
        const nodo = contenedorRef.current;
        if (!nodo || typeof ResizeObserver === 'undefined') return undefined;
        const medir = () => setAltoChat(nodo.offsetHeight);
        medir();
        const observador = new ResizeObserver(medir);
        observador.observe(nodo);
        return () => observador.disconnect();
    }, [contenedorRef, habilitado]);

    const { disposicion: calculada, altoPanel } = resolverDisposicion({
        previo: disposicion,
        conversacion: habilitado && conversacion,
        altoChat,
        altoVentana,
        abajo,
        arriba,
        minPanel: minAlto,
    });

    useLayoutEffect(() => {
        if (calculada !== disposicion) setDisposicion(calculada);
    }, [calculada, disposicion]);

    useEffect(() => {
        const estilo = document.documentElement.style;
        if (calculada === DISPOSICION.apilado) estilo.setProperty(VARIABLE_ALTO_PANEL, `${altoPanel}px`);
        else estilo.removeProperty(VARIABLE_ALTO_PANEL);
        return () => estilo.removeProperty(VARIABLE_ALTO_PANEL);
    }, [calculada, altoPanel]);

    return {
        disposicion: calculada,
        derechaPanel: derecha,
        altoMaximo: altoVentana - (arriba || ARRIBA_POR_OMISION) - abajo,
    };
};
