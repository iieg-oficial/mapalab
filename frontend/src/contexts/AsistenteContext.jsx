/* eslint-disable react-refresh/only-export-components */
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { useIsNonProd } from '@hooks/useDevTools';
import { useZenMode } from '@pages/maps/components/ZenMode';

const NADA = () => {};
const INACTIVO = { habilitado: false, abierto: false, abrir: NADA, cerrar: NADA, alternar: NADA };

const AsistenteContext = createContext(INACTIVO);

export const useAsistenteAbierto = () => useContext(AsistenteContext);

export const AsistenteProvider = ({ children }) => {
    const habilitado = useIsNonProd();
    const { isZenMode, setIsZenMode } = useZenMode() || {};
    const zenRef = useRef(false);
    zenRef.current = !!isZenMode;
    const [abierto, setAbierto] = useState(false);

    const abrir = useCallback(() => setAbierto(true), []);
    const cerrar = useCallback(() => setAbierto(false), []);
    const alternar = useCallback(() => setAbierto(v => !v), []);

    useEffect(() => {
        if (!abierto) return undefined;
        const zenPrevio = zenRef.current;
        setIsZenMode?.(true);
        return () => setIsZenMode?.(zenPrevio);
    }, [abierto, setIsZenMode]);

    const valor = useMemo(
        () => ({ habilitado, abierto: habilitado && abierto, abrir, cerrar, alternar }),
        [habilitado, abierto, abrir, cerrar, alternar],
    );

    return <AsistenteContext.Provider value={valor}>{children}</AsistenteContext.Provider>;
};
