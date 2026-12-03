import { useEffect } from 'react';
import { esCampoEditable } from '../helpers/atajoBuscador';

const ID_BUSCADOR = 'buscador-capas';

const enfocarBuscador = () => {
    const input = document.getElementById(ID_BUSCADOR);
    if (!input) return false;
    input.focus({ preventScroll: true });
    input.select();
    return true;
};

const useAtajosDelSider = ({ isMobile, handleToggleLock, requestSearchFocus }) => {
    useEffect(() => {
        const handleKeyDown = (e) => {
            const tecla = e.key.toLowerCase();
            if (e.altKey && tecla === 'b') {
                e.preventDefault();
                if (!isMobile) handleToggleLock();
                return;
            }
            if ((e.ctrlKey || e.metaKey) && tecla === 'k') {
                e.preventDefault();
                if (enfocarBuscador()) return;
                requestSearchFocus();
                return;
            }
            const sinModificadores = !e.ctrlKey && !e.metaKey && !e.altKey;
            if (e.key === '/' && sinModificadores && !esCampoEditable(e.target) && !esCampoEditable(document.activeElement)) {
                e.preventDefault();
                if (enfocarBuscador()) return;
                requestSearchFocus();
            }
        };

        window.addEventListener('keydown', handleKeyDown);
        return () => window.removeEventListener('keydown', handleKeyDown);
    }, [isMobile, handleToggleLock, requestSearchFocus]);
};

export default useAtajosDelSider;
