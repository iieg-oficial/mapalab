import { useEffect, useRef, useState } from 'react';
import { useClearance } from 'biombo/react';
import Tooltip from '@components/Tooltip';
import { MobileSheetCloseButton } from '@components/MobileSheet';
import { useOutsideClick } from '@hooks/useOutsideClick';
import { useIsMobile } from '@hooks/useIsMobile';
import { useIsNonProd } from '@hooks/useDevTools';
import { useAreaUtil } from '@contexts/AreaUtilContext';
import { ANCHO_PANEL_CAPAS, SUPERFICIE_PANEL } from '@constants/panelCapas';
import { useAsistente } from '@pages/maps/hooks/useAsistente';
import { useDisposicionAsistente } from '@pages/maps/hooks/useDisposicionAsistente';
import { DISPOSICION } from '@pages/maps/helpers/asistenteDisposicion';
import AsistentePanel from './AsistentePanel';
import AsistenteEntrada from './AsistenteEntrada';

const AsistenteFlotante = () => {
    const betaActivo = useIsNonProd();
    const isMobile = useIsMobile();
    const { margenes } = useAreaUtil();
    const { intercambios, ocupado, preguntar, limpiar, deshacer } = useAsistente();
    const [encima, setEncima] = useState(false);
    const [activado, setActivado] = useState(false);
    const [texto, setTexto] = useState('');
    const contenedorRef = useRef(null);
    const inputRef = useRef(null);
    const scrollRef = useRef(null);
    const refs = useRef([contenedorRef]).current;
    const hayConversacion = intercambios.length > 0;
    const abierto = encima || activado || texto !== '' || hayConversacion;
    const abajo = (isMobile ? 56 : 44) + margenes.bottom;
    const { disposicion, derechaPanel, altoMaximo } = useDisposicionAsistente({
        contenedorRef,
        conversacion: hayConversacion,
        habilitado: betaActivo && !isMobile,
        abajo,
    });
    const apilado = disposicion === DISPOSICION.apilado;
    const derecha = useClearance(contenedorRef, {
        side: 'right',
        base: (isMobile ? 16 : 8) + margenes.right,
        gap: 12,
        enabled: !isMobile && !apilado,
    });

    useEffect(() => {
        const nodo = scrollRef.current;
        if (nodo) nodo.scrollTop = nodo.scrollHeight;
    }, [intercambios]);

    const cerrarSiVacio = () => {
        if (texto === '' && !hayConversacion) setActivado(false);
    };

    useOutsideClick(refs, cerrarSiVacio);

    if (!betaActivo) return null;

    const abrir = () => {
        setActivado(true);
        inputRef.current?.focus({ preventScroll: true });
    };

    const escape = () => {
        setTexto('');
        if (!hayConversacion) {
            setActivado(false);
            inputRef.current?.blur();
        }
    };

    const enviar = () => {
        preguntar(texto.trim());
        setTexto('');
    };

    const cerrar = () => {
        limpiar();
        setTexto('');
        setActivado(false);
        setEncima(false);
    };

    return (
        <div
            ref={contenedorRef}
            data-asistente
            onMouseEnter={() => setEncima(true)}
            onMouseLeave={() => setEncima(false)}
            onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) cerrarSiVacio(); }}
            className="fixed z-12 flex flex-col items-end gap-2 transition-[right] duration-300 ease-out"
            style={{
                right: apilado ? derechaPanel : derecha,
                bottom: abajo,
                maxHeight: isMobile ? '60dvh' : altoMaximo,
            }}
        >
            {hayConversacion && (
                <section aria-label="Conversación con el asistente" className={`${ANCHO_PANEL_CAPAS} min-h-0 flex flex-col ${SUPERFICIE_PANEL}`}>
                    <div className="flex justify-end shrink-0 px-3 pt-2 opacity-70 hover:opacity-100 transition-opacity">
                        <Tooltip content="Cerrar la conversación" placement="left">
                            <MobileSheetCloseButton onClick={cerrar} />
                        </Tooltip>
                    </div>
                    <div ref={scrollRef} className="min-h-0 overflow-y-auto flex flex-col gap-5 px-3 pb-3">
                        {intercambios.map((intercambio, i) => (
                            <AsistentePanel
                                key={intercambio.id}
                                {...intercambio}
                                ultimo={i === intercambios.length - 1}
                                onDeshacer={() => deshacer(intercambio.id)}
                            />
                        ))}
                    </div>
                </section>
            )}
            <AsistenteEntrada
                abierto={abierto}
                texto={texto}
                onTexto={setTexto}
                onEnviar={enviar}
                ocupado={ocupado}
                inputRef={inputRef}
                onAbrir={abrir}
                onEscape={escape}
            />
        </div>
    );
};

export default AsistenteFlotante;
