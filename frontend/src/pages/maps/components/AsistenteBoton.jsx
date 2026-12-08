import PillCloseButton from '@components/PillCloseButton';
import Tooltip from '@components/Tooltip';
import { useAsistenteAbierto } from '@contexts/AsistenteContext';
import { useBordeAsistente } from '@pages/maps/hooks/useBordeAsistente';
import { useHayConversacionGuardada } from '@pages/maps/hooks/conversacionAsistente';

export const IconoAsistente = ({ className = 'size-5' }) => (
    <svg xmlns="http://www.w3.org/2000/svg" className={className} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
        <path d="M12 2c.4 4.6 1.9 7.3 4.3 8.4 1.3.6 3 1.1 5.7 1.6-2.7.5-4.4 1-5.7 1.6C13.9 14.7 12.4 17.4 12 22c-.4-4.6-1.9-7.3-4.3-8.4-1.3-.6-3-1.1-5.7-1.6 2.7-.5 4.4-1 5.7-1.6C10.1 9.3 11.6 6.6 12 2z" />
    </svg>
);

const SOMBRA = 'shadow-[0_5px_20px_#1A26641A]';
const TAMANO_CERRAR = { 'size-6': 'sm' };

const AsistenteBoton = ({ sizeClass = 'size-5', placement = 'right' }) => {
    const { habilitado, abierto, abrir, cerrar } = useAsistenteAbierto();
    const hayGuardada = useHayConversacionGuardada();
    const { ref, hoverProps } = useBordeAsistente();

    if (!habilitado) return null;

    if (abierto) {
        return (
            <span data-asistente-boton className="contents">
                <PillCloseButton
                    onClick={(e) => { e.stopPropagation(); cerrar(); }}
                    tooltip="Cerrar el asistente"
                    ariaLabel="Cerrar el asistente"
                    size={TAMANO_CERRAR[sizeClass] || 'xs'}
                    placement={placement}
                    reveal="siempre"
                />
            </span>
        );
    }

    const etiqueta = hayGuardada ? 'Volver a la conversación' : 'Preguntarle al mapa';

    return (
        <Tooltip content={etiqueta} placement={placement} delay={300} variant="soft">
            <button
                ref={ref}
                type="button"
                data-asistente-boton
                onClick={(e) => { e.stopPropagation(); abrir(); }}
                aria-label={etiqueta}
                className={`relative ${sizeClass} rounded-full asistente-borde p-0.5 ${SOMBRA} cursor-pointer`}
                {...hoverProps}
            >
                <span className="size-full rounded-full bg-white flex items-center justify-center text-[#5C2472]">
                    <IconoAsistente className="size-3" />
                </span>
                {hayGuardada && <span aria-hidden="true" className="absolute -top-0.5 -right-0.5 size-2 rounded-full bg-orange ring-2 ring-white" />}
            </button>
        </Tooltip>
    );
};

export default AsistenteBoton;
