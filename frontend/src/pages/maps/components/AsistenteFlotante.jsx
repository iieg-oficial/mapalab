import { useEffect, useEffectEvent, useRef, useState } from 'react';
import Tooltip from '@components/Tooltip';
import Icon from '@components/Icon';
import { HIDDEN_SCROLLBAR } from '@constants/global';
import { useOutsideClick } from '@hooks/useOutsideClick';
import { useIsMobile } from '@hooks/useIsMobile';
import { useAreaUtil } from '@contexts/AreaUtilContext';
import { useAsistenteAbierto } from '@contexts/AsistenteContext';
import { useSider } from '@contexts/SiderContext';
import { useZenMode } from './ZenMode';
import { useAsistente } from '@pages/maps/hooks/useAsistente';
import AsistentePanel from './AsistentePanel';
import AsistenteEntrada from './AsistenteEntrada';

const REFS_VACIOS = [];
const PROPIO = '[data-asistente-boton], [data-asistente-entrada], [data-asistente-conversacion], [data-map-sider], [data-capas-activas]';
const ANCHO = 'w-[min(32rem,calc(100vw_-_var(--izq)_-_2rem))]';
const CENTRO = 'left-1/2 translate-x-[calc(var(--izq)/2_-_50%)]';
const ORILLA_SIDER = 16;
const ALTO_ENTRADA = 54;
const SEPARACION = 12;
const MARGEN_SUPERIOR = 24;
const EASE = 'ease-[cubic-bezier(0.22,1,0.36,1)] motion-reduce:transition-none';
const OPACIDADES = ['opacity-100', 'opacity-70', 'opacity-45', 'opacity-30'];
const opacidad = (distancia) => OPACIDADES[Math.min(distancia, OPACIDADES.length - 1)];

const AsistenteFlotante = () => {
    const { abierto, visible, cerrar, minimizar, restaurar } = useAsistenteAbierto();
    const isMobile = useIsMobile();
    const { margenes } = useAreaUtil();
    const { lockMode, expandedWidth, isMobile: siderMovil } = useSider();
    const enZen = !!useZenMode()?.isZenMode;
    const siderFijo = !isMobile && !siderMovil && !enZen && lockMode === 'expanded';
    const izq = `${siderFijo ? ORILLA_SIDER * 2 + expandedWidth : 0}px`;
    const { intercambios, ocupado, preguntar, limpiar, deshacer, valorar } = useAsistente();
    const [texto, setTexto] = useState('');
    const inputRef = useRef(null);
    const scrollRef = useRef(null);
    const hayConversacion = intercambios.length > 0;
    const abajo = (isMobile ? 56 : 44) + margenes.bottom;
    const acoplado = texto !== '' || hayConversacion;
    const base = abajo + ALTO_ENTRADA + SEPARACION;

    const abiertoRef = useRef(abierto);
    const sinRestaurarRef = useRef(false);

    useEffect(() => {
        const estaba = abiertoRef.current;
        abiertoRef.current = abierto;
        if (abierto) {
            inputRef.current?.focus({ preventScroll: true });
            return;
        }
        if (!estaba) return;
        limpiar();
        setTexto('');
    }, [abierto, limpiar]);

    const ocultar = () => {
        minimizar();
        sinRestaurarRef.current = true;
        inputRef.current?.focus({ preventScroll: true });
        sinRestaurarRef.current = false;
    };

    const alEnfocar = () => {
        if (!sinRestaurarRef.current) restaurar();
    };

    const alEscape = useEffectEvent(() => {
        if (visible && hayConversacion) minimizar();
        else cerrar();
    });

    useEffect(() => {
        if (!abierto) return undefined;
        const alTeclear = (e) => { if (e.key === 'Escape') alEscape(); };
        document.addEventListener('keydown', alTeclear);
        return () => document.removeEventListener('keydown', alTeclear);
    }, [abierto]);

    useEffect(() => {
        const nodo = scrollRef.current;
        if (nodo) nodo.scrollTop = nodo.scrollHeight;
    }, [intercambios, visible]);

    useOutsideClick(REFS_VACIOS, (e) => {
        if (e.target.closest(PROPIO)) return;
        if (abierto && !acoplado) cerrar();
    });

    if (!abierto) return null;

    const enviar = () => {
        restaurar();
        preguntar(texto.trim());
        setTexto('');
    };

    const escribir = (valor) => {
        restaurar();
        setTexto(valor);
    };

    return (
        <>
            {visible && hayConversacion && (
                <section
                    data-asistente-conversacion
                    aria-label="Conversación con el asistente"
                    style={{ '--izq': izq, bottom: base, maxHeight: `calc(100dvh - ${base + MARGEN_SUPERIOR}px)` }}
                    className={`fixed ${CENTRO} z-12 ${ANCHO} flex flex-col font-garet transition-[translate,opacity] duration-500 ${EASE} starting:opacity-0`}
                >
                    <div className="flex justify-end shrink-0 px-3 pt-2">
                        <Tooltip content="Minimizar la conversación (Esc)" placement="left">
                            <button type="button" onClick={ocultar} aria-label="Minimizar la conversación" className="cursor-pointer">
                                <Icon name="zoomout" className="size-6" />
                            </button>
                        </Tooltip>
                    </div>
                    <div ref={scrollRef} className={`min-h-0 ${HIDDEN_SCROLLBAR} overscroll-contain px-3 pb-3`}>
                        <div className="flex flex-col gap-5 pt-3">
                            {intercambios.map((intercambio, i) => (
                                <div
                                    key={intercambio.id}
                                    className={`${opacidad(intercambios.length - 1 - i)} hover:opacity-100 focus-within:opacity-100 transition-opacity duration-300 ${EASE}`}
                                >
                                    <AsistentePanel
                                        {...intercambio}
                                        ultimo={i === intercambios.length - 1}
                                        onDeshacer={() => deshacer(intercambio.id)}
                                        onValorar={valor => valorar(intercambio.id, valor)}
                                    />
                                </div>
                            ))}
                        </div>
                    </div>
                </section>
            )}
            <AsistenteEntrada
                texto={texto}
                onTexto={escribir}
                onEnviar={enviar}
                minimizado={hayConversacion && !visible}
                onRestaurar={restaurar}
                onEnfocar={alEnfocar}
                ocupado={ocupado}
                inputRef={inputRef}
                style={{ '--izq': izq, '--abajo': `${abajo}px` }}
                className={`fixed top-1/2 ${CENTRO} z-12 ${ANCHO} transition-[translate,opacity,scale] duration-500 ${EASE} starting:opacity-0 starting:scale-95 ${acoplado ? 'translate-y-[calc(50dvh-100%-var(--abajo))]' : '-translate-y-1/2'}`}
            />
        </>
    );
};

export default AsistenteFlotante;
