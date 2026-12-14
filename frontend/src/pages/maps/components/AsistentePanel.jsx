import { lazy, Suspense, useEffect, useRef, useState } from 'react';
import Icon from '@components/Icon';
import Loading from '@components/Loading';
import AsistenteValoracion from '@pages/maps/components/AsistenteValoracion';
import { lineaFuente } from '@pages/maps/hooks/useAsistente';
import { CONTENEDOR_ITEM_CAPA, RELLENO_ITEM_CAPA } from '@constants/panelCapas';

const AsistenteMarkdown = lazy(() => import('@pages/maps/components/AsistenteMarkdown'));

const COPIADO_MS = 2000;
const ESTADO = 'self-start [text-shadow:0_0_2px_#fff,0_0_6px_#fff,0_0_12px_#fff]';
const PILL = 'rounded-full px-4 py-1.5 text-[14px]/[20px] font-garet font-medium text-[#703088] bg-white hover:bg-[#703088]/10 transition-colors cursor-pointer';

const textoFila = (n) => `En fila: ${n} ${n === 1 ? 'persona' : 'personas'} antes`;

const EstadoPaso = ({ estado }) => {
    if (estado === 'inicio') return <Loading visible={true} size="size-4" border="border-2" color="border-[#703088]" />;
    if (estado === 'error') return <Icon name="close" className="size-4 text-red-600" />;
    return <Icon name="done" className="size-4 text-[#703088]" />;
};

const AsistentePanel = ({ pregunta, pasos, texto, url, fuentes = [], error, activo, aplicado, ultimo, idConsulta, valoracion = 0, cola = 0, onDeshacer, onValorar }) => {
    const [copiado, setCopiado] = useState(false);
    const timerRef = useRef(null);

    useEffect(() => () => clearTimeout(timerRef.current), []);

    const copiar = async () => {
        try {
            await navigator.clipboard.writeText(url);
            setCopiado(true);
            clearTimeout(timerRef.current);
            timerRef.current = setTimeout(() => setCopiado(false), COPIADO_MS);
        } catch {
            window.prompt('Selecciona y copia este enlace:', url);
        }
    };

    const valorable = !activo && Boolean(idConsulta) && Boolean(texto) && !error && Boolean(onValorar);
    const enFila = activo && cola > 0;
    const pensando = activo && !enFila && pasos.length === 0 && !texto && !error;

    return (
        <div className="flex flex-col gap-3 font-garet text-[15px]/[22px] text-[#191919] text-left">
            <p className="self-end max-w-[85%] rounded-[16px] rounded-br-[4px] bg-[#F0E6F6] px-3 py-1.5 text-[#5C2472] wrap-break-word">{pregunta}</p>
            <div className="flex flex-col gap-3" aria-live="polite">
                {pensando && <p className={`${ESTADO} text-[#191919]/75`}>Pensando…</p>}
                {enFila && (
                    <div className={`${ESTADO} flex items-center gap-2 text-[#191919]/75`}>
                        <span className="size-5 flex items-center justify-center shrink-0">
                            <EstadoPaso estado="inicio" />
                        </span>
                        <span>{textoFila(cola)}</span>
                    </div>
                )}
                {pasos.length > 0 && (
                    <ul className={`${ESTADO} flex flex-col gap-1.5`}>
                        {pasos.map((paso, i) => (
                            <li key={`${paso.tool}-${i}`} className="flex items-center gap-2">
                                <span className="size-5 flex items-center justify-center shrink-0">
                                    <EstadoPaso estado={paso.estado} />
                                </span>
                                <span>{paso.etiqueta}</span>
                            </li>
                        ))}
                    </ul>
                )}
                {(texto || fuentes.length > 0) && (
                    <div className={`self-start max-w-full flex flex-col gap-2 bg-white ${CONTENEDOR_ITEM_CAPA} ${RELLENO_ITEM_CAPA}`}>
                        {texto && (
                            <Suspense fallback={<p className="whitespace-pre-wrap">{texto}</p>}>
                                <AsistenteMarkdown texto={texto} />
                            </Suspense>
                        )}
                        {fuentes.length > 0 && (
                            <ul className="flex flex-col gap-0.5 text-[12px]/[18px] text-[#191919]/60">
                                {fuentes.map((f, i) => <li key={`${f.id}-${i}`}>{lineaFuente(f)}</li>)}
                            </ul>
                        )}
                    </div>
                )}
                {error && <p className={`${ESTADO} text-red-600`}>{error}</p>}
                {!activo && !texto && !error && pasos.length === 0 && <p className={`${ESTADO} text-[#191919]/75`}>Sin respuesta</p>}
                {(url || (aplicado && ultimo) || valorable) && (
                    <div className="flex flex-wrap items-center gap-2">
                        {url && <button type="button" onClick={copiar} className={PILL}>{copiado ? 'Enlace copiado' : 'Copiar enlace'}</button>}
                        {aplicado && ultimo && <button type="button" onClick={onDeshacer} className={PILL}>Deshacer</button>}
                        {valorable && <AsistenteValoracion valoracion={valoracion} onValorar={onValorar} />}
                    </div>
                )}
            </div>
        </div>
    );
};

export default AsistentePanel;
