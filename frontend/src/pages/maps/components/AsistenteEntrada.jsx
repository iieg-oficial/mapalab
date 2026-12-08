import { useBordeAsistente } from '@pages/maps/hooks/useBordeAsistente';
import { ALTO_CAPAS_MINIMIZADO } from '@constants/panelCapas';
import { IconoAsistente } from './AsistenteBoton';

const IconoEnviar = () => (
    <svg xmlns="http://www.w3.org/2000/svg" className="size-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M12 19V5M5 12l7-7 7 7" />
    </svg>
);

const AsistenteEntrada = ({ texto, onTexto, onEnviar, ocupado, inputRef, className = '', style }) => {
    const { ref, encima, hoverProps } = useBordeAsistente();
    const puedeEnviar = texto.trim().length >= 2 && !ocupado;

    const enviar = (e) => {
        e.preventDefault();
        if (puedeEnviar) onEnviar();
    };

    return (
        <form
            ref={ref}
            data-asistente-entrada
            onSubmit={enviar}
            data-quieto={!ocupado && !encima ? '' : undefined}
            style={style}
            className={`asistente-borde rounded-full p-0.5 shadow-[0_2px_8px_rgba(0,0,0,0.15)] overflow-hidden ${className}`}
            {...hoverProps}
        >
            <div className={`flex items-center gap-2 pl-4 ${ALTO_CAPAS_MINIMIZADO} rounded-full bg-white`}>
                <IconoAsistente className="size-5 shrink-0 text-[#5C2472]" />
                <input
                    ref={inputRef}
                    type="text"
                    value={texto}
                    onChange={(e) => onTexto(e.target.value)}
                    placeholder="Pregúntale al mapa…"
                    aria-label="Pregúntale al mapa"
                    autoComplete="off"
                    className="flex-1 min-w-0 border-none outline-none bg-transparent font-garet text-[14px]/[20px] text-[#191919] placeholder:text-[#191919]/60"
                />
                <button
                    type="submit"
                    disabled={!puedeEnviar}
                    aria-label="Enviar pregunta"
                    className="size-10 mr-1.5 shrink-0 flex items-center justify-center rounded-full bg-[#5C2472] text-white transition-opacity disabled:opacity-30 enabled:cursor-pointer"
                >
                    <IconoEnviar />
                </button>
            </div>
        </form>
    );
};

export default AsistenteEntrada;
