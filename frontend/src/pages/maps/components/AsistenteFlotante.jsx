import { useEffect, useRef, useState } from 'react';
import Tooltip from '@components/Tooltip';
import { MobileSheetCloseButton } from '@components/MobileSheet';
import { useOutsideClick } from '@hooks/useOutsideClick';
import { useIsMobile } from '@hooks/useIsMobile';
import { useAreaUtil } from '@contexts/AreaUtilContext';
import { useAsistenteAbierto } from '@contexts/AsistenteContext';
import { SUPERFICIE_PANEL } from '@constants/panelCapas';
import { useAsistente } from '@pages/maps/hooks/useAsistente';
import AsistentePanel from './AsistentePanel';
import AsistenteEntrada from './AsistenteEntrada';

const REFS_VACIOS = [];
const PROPIO = '[data-asistente-boton], [data-asistente-entrada], [data-asistente-conversacion]';
const ANCHO = 'w-[min(32rem,calc(100vw-2rem))]';
const ALTO_ENTRADA = 54;
const SEPARACION = 12;
const MARGEN_SUPERIOR = 24;
const EASE = 'ease-[cubic-bezier(0.22,1,0.36,1)] motion-reduce:transition-none';
const DESVANECIDO = '[mask-image:linear-gradient(to_bottom,transparent,#000_4.5rem)]';

const AsistenteFlotante = () => {
    const { abierto, cerrar } = useAsistenteAbierto();
    const isMobile = useIsMobile();
    const { margenes } = useAreaUtil();
    const { intercambios, ocupado, preguntar, limpiar, deshacer } = useAsistente();
    const [texto, setTexto] = useState('');
    const inputRef = useRef(null);
    const scrollRef = useRef(null);
    const hayConversacion = intercambios.length > 0;
    const abajo = (isMobile ? 56 : 44) + margenes.bottom;
    const acoplado = texto !== '' || hayConversacion;
    const base = abajo + ALTO_ENTRADA + SEPARACION;

    useEffect(() => {
        if (!abierto) {
            limpiar();
            setTexto('');
            return;
        }
        inputRef.current?.focus({ preventScroll: true });
    }, [abierto, limpiar]);

    useEffect(() => {
        if (!abierto) return undefined;
        const alTeclear = (e) => { if (e.key === 'Escape') cerrar(); };
        document.addEventListener('keydown', alTeclear);
        return () => document.removeEventListener('keydown', alTeclear);
    }, [abierto, cerrar]);

    useEffect(() => {
        const nodo = scrollRef.current;
        if (nodo) nodo.scrollTop = nodo.scrollHeight;
    }, [intercambios]);

    useOutsideClick(REFS_VACIOS, (e) => {
        if (e.target.closest(PROPIO)) return;
        if (abierto && !acoplado) cerrar();
    });

    if (!abierto) return null;

    const enviar = () => {
        preguntar(texto.trim());
        setTexto('');
    };

    return (
        <>
            {hayConversacion && (
                <section
                    data-asistente-conversacion
                    aria-label="Conversación con el asistente"
                    style={{ bottom: base, maxHeight: `calc(100dvh - ${base + MARGEN_SUPERIOR}px)` }}
                    className={`fixed left-1/2 -translate-x-1/2 z-12 ${ANCHO} flex flex-col ${SUPERFICIE_PANEL} transition-opacity duration-500 starting:opacity-0 motion-reduce:transition-none`}
                >
                    <div className="flex justify-end shrink-0 px-3 pt-2 opacity-70 hover:opacity-100 transition-opacity">
                        <Tooltip content="Cerrar la conversación (Esc)" placement="left">
                            <MobileSheetCloseButton onClick={cerrar} />
                        </Tooltip>
                    </div>
                    <div ref={scrollRef} className={`min-h-0 overflow-y-auto overscroll-contain px-3 pb-3 ${DESVANECIDO}`}>
                        <div className="flex flex-col gap-5 pt-12">
                            {intercambios.map((intercambio, i) => (
                                <AsistentePanel
                                    key={intercambio.id}
                                    {...intercambio}
                                    ultimo={i === intercambios.length - 1}
                                    onDeshacer={() => deshacer(intercambio.id)}
                                />
                            ))}
                        </div>
                    </div>
                </section>
            )}
            <AsistenteEntrada
                texto={texto}
                onTexto={setTexto}
                onEnviar={enviar}
                ocupado={ocupado}
                inputRef={inputRef}
                style={{ '--abajo': `${abajo}px` }}
                className={`fixed top-1/2 left-1/2 -translate-x-1/2 z-12 ${ANCHO} transition-[translate,opacity,scale] duration-500 ${EASE} starting:opacity-0 starting:scale-95 ${acoplado ? 'translate-y-[calc(50dvh-100%-var(--abajo))]' : '-translate-y-1/2'}`}
            />
        </>
    );
};

export default AsistenteFlotante;
