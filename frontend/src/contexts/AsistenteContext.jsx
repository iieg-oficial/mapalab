/* eslint-disable react-refresh/only-export-components */
import { createContext, useCallback, useContext, useEffect, useEffectEvent, useMemo, useRef, useState } from 'react';
import { useIsNonProd } from '@hooks/useDevTools';
import { useSider } from '@contexts/SiderContext';
import { useZenMode } from '@pages/maps/components/ZenMode';
import { fijarMinimapaEncendido } from '@pages/maps/hooks/useMinimapaEncendido';

const NADA = () => {};
const INACTIVO = {
    habilitado: false,
    abierto: false,
    minimizado: false,
    visible: false,
    senalInterfaz: 0,
    abrir: NADA,
    cerrar: NADA,
    minimizar: NADA,
    restaurar: NADA,
};

const AsistenteContext = createContext(INACTIVO);

export const useAsistenteAbierto = () => useContext(AsistenteContext);

export const useAlMinimizarInterfaz = (accion) => {
    const { senalInterfaz } = useContext(AsistenteContext);
    const vistaRef = useRef(senalInterfaz);
    const ejecutar = useEffectEvent(accion);

    useEffect(() => {
        if (senalInterfaz === vistaRef.current) return;
        vistaRef.current = senalInterfaz;
        ejecutar();
    }, [senalInterfaz]);
};

export const AsistenteProvider = ({ children }) => {
    const habilitado = useIsNonProd();
    const { closeSider, forzarCandado } = useSider();
    const [abierto, setAbierto] = useState(false);
    const [minimizado, setMinimizado] = useState(false);
    const [senalInterfaz, setSenalInterfaz] = useState(0);
    const { isZenMode, setIsZenMode } = useZenMode() || {};
    const zenRef = useRef(false);
    zenRef.current = !!isZenMode;
    const enPantalla = habilitado && abierto;

    useEffect(() => {
        if (!enPantalla) return undefined;
        const zenPrevio = zenRef.current;
        forzarCandado?.('mobile');
        setIsZenMode?.(true);
        return () => {
            forzarCandado?.(null);
            setIsZenMode?.(zenPrevio);
        };
    }, [enPantalla, forzarCandado, setIsZenMode]);

    const abrir = useCallback(() => {
        if (!abierto) {
            setSenalInterfaz(n => n + 1);
            fijarMinimapaEncendido(false, { persistir: false });
            closeSider();
        }
        setAbierto(true);
        setMinimizado(false);
    }, [abierto, closeSider]);

    const cerrar = useCallback(() => {
        setAbierto(false);
        setMinimizado(false);
    }, []);

    const minimizar = useCallback(() => setMinimizado(true), []);
    const restaurar = useCallback(() => setMinimizado(false), []);

    const valor = useMemo(() => {
        const vivo = habilitado && abierto;
        return {
            habilitado,
            abierto: vivo,
            minimizado: vivo && minimizado,
            visible: vivo && !minimizado,
            senalInterfaz,
            abrir,
            cerrar,
            minimizar,
            restaurar,
        };
    }, [habilitado, abierto, minimizado, senalInterfaz, abrir, cerrar, minimizar, restaurar]);

    return <AsistenteContext.Provider value={valor}>{children}</AsistenteContext.Provider>;
};
