import { useRef, useState } from 'react';
import Panel from '@components/Panel';
import Tooltip from '@components/Tooltip';
import { useSider } from '@contexts/SiderContext';
import { trackMunicipioPanelOpen } from '@services/analyticsService';
import { SCOPE_TYPES } from '@pages/maps/hooks/useMunicipioMode';
import { textoNombres } from '@pages/maps/helpers/nombresMunicipios';
import MunicipioFilterPanel from './MunicipioFilterPanel';

const buildLabel = (municipioMode) => {
    const { active, scope, scopeLabel } = municipioMode;
    if (!active || !scope?.type) return 'Jalisco';
    if (scope.type === SCOPE_TYPES.ZMG) return 'ZMG';
    if (scope.type === SCOPE_TYPES.REGION) return scope.value || 'Región';
    return scopeLabel || 'Jalisco';
};

const SIGLA_POR_SCOPE = {
    [SCOPE_TYPES.MUNICIPIO]: 'MUN',
    [SCOPE_TYPES.REGION]: 'REG',
    [SCOPE_TYPES.ZMG]: 'ZMG',
};

const buildSigla = ({ active, scope }) => (active && SIGLA_POR_SCOPE[scope?.type]) || 'JAL';

const MunicipioFilterButton = ({ municipioMode, onOpenChange, collapsed = false }) => {
    const [isOpen, setIsOpen] = useState(false);
    const anchorRef = useRef(null);
    const { isMobile } = useSider();


    if (!municipioMode) return null;

    const handleSetOpen = (open) => {
        setIsOpen(open);
        onOpenChange?.(open);
        if (open) {
            trackMunicipioPanelOpen({ source: municipioMode.sourceId, active: municipioMode.active });
        }
    };

    const label = buildLabel(municipioMode);
    const isActive = !!municipioMode.scope?.type && municipioMode.active;
    const showLabel = !isMobile && !collapsed;
    const nombres = isActive ? (municipioMode.municipioContext?.nombres || []) : [];
    const ayuda = nombres.length > 1 ? textoNombres(nombres) : 'Vista por municipio';

    return (
        <div className={`flex flex-col relative ${showLabel ? 'flex-1 min-w-0' : ''}`}>
            <Tooltip content={ayuda} placement="top" delay={300}>
                <button
                    ref={anchorRef}
                    type="button"
                    onClick={() => handleSetOpen(!isOpen)}
                    className={[
                        'flex items-center justify-center relative',
                        showLabel ? 'w-full px-3' : 'w-12.5',
                        'h-12.5 rounded-[30px] transition',
                        isActive
                            ? 'bg-[#FFF2E5] text-[#FF8300] ring ring-[#FF8300] hover:shadow-[0_6px_6px_#FF830034]'
                            : 'bg-[#5C247234] hover:bg-[#D8DFF0] text-purple hover:shadow-[0_6px_6px_#5C247234]',
                        'font-garet font-bold text-[13px]',
                    ].join(' ')}
                    aria-label="Vista por municipio"
                >
                    {showLabel ? (
                        <span className="truncate w-full text-center">{label}</span>
                    ) : (
                        <span className="text-[10px] font-bold">{buildSigla(municipioMode)}</span>
                    )}
                </button>
            </Tooltip>

            <Panel
                open={isOpen}
                anchorRef={anchorRef}
                onClose={() => handleSetOpen(false)}
                variant="solid"
                width="w-80"
                maxHeight="max-h-[32rem] max-md:max-h-[calc(100dvh-6rem)]"
                className="z-50 mt-4 shadow-none border-none rounded-[14px]"
                placement="bottom-end"
                mobileFullscreen={false}
                hideHeader
                noPadding
                bg="bg-transparent"
            >
                <MunicipioFilterPanel municipioMode={municipioMode} onClose={() => handleSetOpen(false)} />
            </Panel>
        </div>
    );
};

export default MunicipioFilterButton;
