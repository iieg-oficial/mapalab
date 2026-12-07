import { useEffect, useRef, useState } from 'react';
import { useClearance } from 'biombo/react';
import PillCloseButton from '@components/PillCloseButton';
import { useOutsideClick } from '@hooks/useOutsideClick';
import { useIsMobile } from '@hooks/useIsMobile';
import { useIsNonProd } from '@hooks/useDevTools';
import { useAreaUtil } from '@contexts/AreaUtilContext';
import { useAsistente } from '@pages/maps/hooks/useAsistente';
import AsistentePanel from './AsistentePanel';
import AsistenteEntrada, { ANCHO_ABIERTO } from './AsistenteEntrada';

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
    const derecha = useClearance(contenedorRef, {
        side: 'right',
        base: (isMobile ? 16 : 8) + margenes.right,
        gap: 12,
        enabled: !isMobile,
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
                right: derecha,
                bottom: (isMobile ? 56 : 44) + margenes.bottom,
            }}
        >
            {hayConversacion && (
                <section aria-label="Conversación con el asistente" className={`relative ${ANCHO_ABIERTO} rounded-[16px] bg-[#F9FBFF] shadow-[0_5px_20px_#1A26641A]`}>
                    <div className="absolute top-2 right-2">
                        <PillCloseButton onClick={cerrar} tooltip="Cerrar la conversación" ariaLabel="Cerrar la conversación" size="sm" reveal="siempre" placement="left" />
                    </div>
                    <div ref={scrollRef} className="max-h-[50vh] overflow-y-auto flex flex-col gap-5 p-4 pr-10">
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
