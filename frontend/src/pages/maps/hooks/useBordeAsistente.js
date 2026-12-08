import { useCallback, useEffect, useRef, useState } from 'react';

const RAPIDEZ_ACTIVO = 4;
const SUAVIZADO = 0.12;

const animacionBorde = (nodo) => nodo?.getAnimations?.().find(a => a.animationName === 'asistente-giro');

export const useBordeAsistente = (forzado = false) => {
    const ref = useRef(null);
    const cuadroRef = useRef(0);
    const [encima, setEncima] = useState(false);
    const [enfocado, setEnfocado] = useState(false);
    const rapido = encima || enfocado || forzado;

    const acelerar = useCallback((objetivo) => {
        cancelAnimationFrame(cuadroRef.current);
        const paso = () => {
            const animacion = animacionBorde(ref.current);
            if (!animacion) return;
            const actual = animacion.playbackRate;
            const siguiente = Math.abs(objetivo - actual) < 0.02 ? objetivo : actual + (objetivo - actual) * SUAVIZADO;
            animacion.updatePlaybackRate(siguiente);
            if (siguiente !== objetivo) cuadroRef.current = requestAnimationFrame(paso);
        };
        cuadroRef.current = requestAnimationFrame(paso);
    }, []);

    useEffect(() => {
        acelerar(rapido ? RAPIDEZ_ACTIVO : 1);
    }, [rapido, acelerar]);

    useEffect(() => () => cancelAnimationFrame(cuadroRef.current), []);

    const alEntrar = useCallback(() => setEncima(true), []);
    const alSalir = useCallback(() => setEncima(false), []);
    const alEnfocar = useCallback(() => setEnfocado(true), []);
    const alDesenfocar = useCallback((e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setEnfocado(false);
    }, []);

    return {
        ref,
        rapido,
        hoverProps: { onPointerEnter: alEntrar, onPointerLeave: alSalir, onFocus: alEnfocar, onBlur: alDesenfocar },
    };
};
