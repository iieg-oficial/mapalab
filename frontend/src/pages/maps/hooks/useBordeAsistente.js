import { useCallback, useEffect, useRef, useState } from 'react';

const RAPIDEZ_ENCIMA = 4;
const SUAVIZADO = 0.12;

const animacionBorde = (nodo) => nodo?.getAnimations?.().find(a => a.animationName === 'asistente-giro');

export const useBordeAsistente = () => {
    const ref = useRef(null);
    const cuadroRef = useRef(0);
    const [encima, setEncima] = useState(false);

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

    useEffect(() => () => cancelAnimationFrame(cuadroRef.current), []);

    const alEntrar = useCallback(() => {
        setEncima(true);
        acelerar(RAPIDEZ_ENCIMA);
    }, [acelerar]);

    const alSalir = useCallback(() => {
        setEncima(false);
        acelerar(1);
    }, [acelerar]);

    return { ref, encima, hoverProps: { onPointerEnter: alEntrar, onPointerLeave: alSalir } };
};
