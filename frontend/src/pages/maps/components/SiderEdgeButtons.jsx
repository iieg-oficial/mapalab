import SiderModeButton from './SiderModeButton';
import AsistenteBoton from './AsistenteBoton';
import EventoFunButton from './EventoFunButton';
import SesionBoton from './Sesion/SesionBoton';
import BotonDiaDeMuertos from './DiaDeMuertos/BotonDiaDeMuertos';

const SiderEdgeButtons = ({ layout, isMobile, lockMode, isExpanded, onToggle, onSelect, funEvento }) => {
    if (isMobile) {
        return (
            <div data-sider-nohover className="absolute right-0 bottom-0 translate-x-3 translate-y-1/2 z-10 flex items-center gap-1">
                <AsistenteBoton sizeClass="size-7" placement="bottom" />
                {funEvento && <EventoFunButton evento={funEvento} sizeClass="size-6" iconSize={14} avisoPlacement="bottom" />}
                <BotonDiaDeMuertos sizeClass="size-7" avisoPlacement="bottom" />
                <SesionBoton sizeClass="size-6" placement="bottom-end" />
            </div>
        );
    }

    const modeButton = <SiderModeButton lockMode={lockMode} isExpanded={isExpanded} onToggle={onToggle} onSelect={onSelect} />;
    const funButton = funEvento && (
        <EventoFunButton evento={funEvento} sizeClass="size-5" iconSize={12} avisoPlacement={layout === 'row' ? 'bottom' : 'right'} />
    );

    if (layout === 'row') {
        return (
            <div data-sider-nohover className="absolute right-0 bottom-0 translate-x-2.5 translate-y-1/2 z-10 flex flex-row-reverse items-center gap-1">
                {modeButton}
                <AsistenteBoton placement="bottom" />
                {funButton}
                <BotonDiaDeMuertos avisoPlacement="bottom" />
                <SesionBoton placement="bottom-end" />
            </div>
        );
    }

    return (
        <div data-sider-nohover className="absolute right-0 top-full translate-x-1/2 -translate-y-2.5 z-10 flex flex-col items-center gap-2.5">
            <div className="absolute bottom-full left-1/2 -translate-x-1/2 mb-2.5 flex">
                <SesionBoton placement="right-start" />
            </div>
            {modeButton}
            <AsistenteBoton />
            {funButton}
            <BotonDiaDeMuertos />
        </div>
    );
};

export default SiderEdgeButtons;
