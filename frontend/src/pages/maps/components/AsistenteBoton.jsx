import Tooltip from '@components/Tooltip';
import { useAsistenteAbierto } from '@contexts/AsistenteContext';
import { useBordeAsistente } from '@pages/maps/hooks/useBordeAsistente';

export const IconoAsistente = ({ className = 'size-5' }) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={className} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
        <path d="M12 2c.4 4.6 1.9 7.3 4.3 8.4 1.3.6 3 1.1 5.7 1.6-2.7.5-4.4 1-5.7 1.6C13.9 14.7 12.4 17.4 12 22c-.4-4.6-1.9-7.3-4.3-8.4-1.3-.6-3-1.1-5.7-1.6 2.7-.5 4.4-1 5.7-1.6C10.1 9.3 11.6 6.6 12 2z" />
    </svg>
);

const AsistenteBoton = ({ sizeClass = 'size-6', placement = 'right' }) => {
    const { habilitado, abierto, alternar } = useAsistenteAbierto();
    const { ref, hoverProps } = useBordeAsistente();

    if (!habilitado) return null;

    return (
        <Tooltip content="Preguntarle al mapa" placement={placement} delay={300} variant="soft">
            <button
                ref={ref}
                type="button"
                data-asistente-boton
                data-quieto={abierto ? '' : undefined}
                onClick={(e) => { e.stopPropagation(); alternar(); }}
                aria-label="Preguntarle al mapa"
                aria-expanded={abierto}
                className={`asistente-borde ${sizeClass} rounded-full p-0.5 shadow-[0_5px_20px_#1A26641A] cursor-pointer`}
                {...hoverProps}
            >
                <span className="size-full rounded-full bg-white flex items-center justify-center text-[#5C2472]">
                    <IconoAsistente className="size-3.5" />
                </span>
            </button>
        </Tooltip>
    );
};

export default AsistenteBoton;
