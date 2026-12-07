import Tooltip from '@components/Tooltip';
import { ANCHO_PANEL_CAPAS, LADO_CAPAS_MINIMIZADO, ALTO_CAPAS_MINIMIZADO } from '@constants/panelCapas';

export const IconoAsistente = ({ className = 'size-5' }) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={className} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
        <path d="M12 2c.4 4.6 1.9 7.3 4.3 8.4 1.3.6 3 1.1 5.7 1.6-2.7.5-4.4 1-5.7 1.6C13.9 14.7 12.4 17.4 12 22c-.4-4.6-1.9-7.3-4.3-8.4-1.3-.6-3-1.1-5.7-1.6 2.7-.5 4.4-1 5.7-1.6C10.1 9.3 11.6 6.6 12 2z" />
    </svg>
);

const IconoEnviar = () => (
    <svg xmlns="http://www.w3.org/2000/svg" className="size-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M12 19V5M5 12l7-7 7 7" />
    </svg>
);

const AsistenteEntrada = ({ abierto, texto, onTexto, onEnviar, ocupado, inputRef, onAbrir, onEscape }) => {
    const puedeEnviar = texto.trim().length >= 2 && !ocupado;

    const enviar = (e) => {
        e.preventDefault();
        if (puedeEnviar) onEnviar();
    };

    return (
        <form
            onSubmit={enviar}
            data-quieto={abierto && !ocupado ? '' : undefined}
            className={`asistente-borde rounded-full p-0.5 shadow-[0_2px_8px_rgba(0,0,0,0.15)] self-end shrink-0 overflow-hidden transition-[width] duration-300 ease-out ${abierto ? ANCHO_PANEL_CAPAS : 'w-13.5'}`}
        >
            <div className={`flex items-center ${ALTO_CAPAS_MINIMIZADO} rounded-full bg-white`}>
                <Tooltip content="Preguntarle al mapa" placement="left" delay={300}>
                    <button
                        type="button"
                        onClick={onAbrir}
                        onFocus={onAbrir}
                        tabIndex={abierto ? -1 : 0}
                        aria-label="Abrir el asistente"
                        className={`${LADO_CAPAS_MINIMIZADO} shrink-0 flex items-center justify-center rounded-full text-[#5C2472] cursor-pointer`}
                    >
                        <IconoAsistente className="size-6" />
                    </button>
                </Tooltip>
                <input
                    ref={inputRef}
                    type="text"
                    value={texto}
                    onChange={(e) => onTexto(e.target.value)}
                    onKeyDown={(e) => { if (e.key === 'Escape') onEscape(); }}
                    placeholder="Pregúntale al mapa…"
                    aria-label="Pregúntale al mapa"
                    autoComplete="off"
                    tabIndex={abierto ? 0 : -1}
                    className="flex-1 min-w-0 border-none outline-none bg-transparent font-garet text-[14px]/[20px] text-[#191919] placeholder:text-[#191919]/60"
                />
                <button
                    type="submit"
                    disabled={!puedeEnviar}
                    tabIndex={abierto ? 0 : -1}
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
