import { useEffect } from 'react';
import { espacioCapasStore } from '../../../helpers/espacioCapasStore';

const RELLENO_LISTA = 8;

export const usePublicarEspacioCapas = (raizRef, activo, seleccionId) => {
    useEffect(() => {
        const raiz = raizRef.current;
        if (!activo || !raiz || typeof ResizeObserver === 'undefined') {
            espacioCapasStore.fijar({ minAlto: 0 });
            return undefined;
        }
        const lista = raiz.querySelector('[data-capas-lista]');
        const medir = () => {
            const item = lista?.querySelector('[data-capa-item][aria-pressed="true"]') ?? lista?.querySelector('[data-capa-item]');
            const caja = raiz.getBoundingClientRect();
            espacioCapasStore.fijar({
                minAlto: Math.ceil(raiz.offsetHeight - (lista?.clientHeight ?? 0) + (item?.offsetHeight ?? 0) + RELLENO_LISTA),
                arriba: Math.round(caja.top),
                derecha: Math.round(document.documentElement.clientWidth - caja.right),
            });
        };
        medir();
        const observador = new ResizeObserver(medir);
        observador.observe(raiz);
        const mutaciones = new MutationObserver(medir);
        if (lista) {
            observador.observe(lista);
            mutaciones.observe(lista, { childList: true, subtree: true, attributes: true, attributeFilter: ['aria-pressed', 'class'] });
        }
        return () => {
            observador.disconnect();
            mutaciones.disconnect();
            espacioCapasStore.fijar({ minAlto: 0 });
        };
    }, [raizRef, activo, seleccionId]);
};
