import { useEffect, useRef, useState } from 'react';
import Icon from '@components/Icon';
import Loading from '@components/Loading';
import { lineaFuente } from '@pages/maps/hooks/useAsistente';

const COPIADO_MS = 2000;
const PILL = 'rounded-full px-4 py-1.5 text-[12px]/[16px] font-garet font-medium text-[#703088] bg-[#F9FBFF] hover:bg-[#703088]/10 transition-colors cursor-pointer';

export const IconoAsistente = ({ className = 'size-5' }) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M9.9 4.6 11 8.5a2 2 0 0 0 1.4 1.4l3.9 1.1-3.9 1.1a2 2 0 0 0-1.4 1.4L9.9 17.4 8.8 13.5a2 2 0 0 0-1.4-1.4L3.5 11l3.9-1.1a2 2 0 0 0 1.4-1.4z" />
        <path d="M18 3v4M16 5h4" />
        <path d="M18 17v4M16 19h4" />
    </svg>
);

const EstadoPaso = ({ estado }) => {
    if (estado === 'inicio') return <Loading visible={true} size="size-3.5" border="border-2" color="border-[#703088]" />;
    if (estado === 'error') return <Icon name="close" className="size-3.5 text-red-600" />;
    return <Icon name="done" className="size-3.5 text-[#703088]" />;
};

const AsistentePanel = ({ pasos, texto, url, fuentes = [], error, activo, aplicado, onDeshacer }) => {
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

    return (
        <div className="px-1 pt-3 flex flex-col gap-3 font-garet text-[13px]/[19px] text-[#191919]" aria-live="polite">
            {pasos.length > 0 && (
                <ul className="flex flex-col gap-1.5">
                    {pasos.map((paso, i) => (
                        <li key={`${paso.tool}-${i}`} className="flex items-center gap-2">
                            <span className="size-4 flex items-center justify-center shrink-0">
                                <EstadoPaso estado={paso.estado} />
                            </span>
                            <span>{paso.etiqueta}</span>
                        </li>
                    ))}
                </ul>
            )}
            {texto && <p className="whitespace-pre-wrap">{texto}</p>}
            {fuentes.length > 0 && (
                <ul className="flex flex-col gap-0.5 text-[11px]/[16px] text-[#191919]/60">
                    {fuentes.map((f, i) => <li key={`${f.id}-${i}`}>{lineaFuente(f)}</li>)}
                </ul>
            )}
            {error && <p className="text-red-600">{error}</p>}
            {!activo && !texto && !error && pasos.length === 0 && <p className="text-[#191919]/60">Sin respuesta</p>}
            {(url || aplicado) && (
                <div className="flex flex-wrap gap-2">
                    {url && <button type="button" onClick={copiar} className={PILL}>{copiado ? 'Enlace copiado' : 'Copiar enlace'}</button>}
                    {aplicado && <button type="button" onClick={onDeshacer} className={PILL}>Deshacer</button>}
                </div>
            )}
        </div>
    );
};

export default AsistentePanel;
