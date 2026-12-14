import { useState } from 'react';
import { LICENCIA_URL } from '@constants/app';
import { useMapsContext } from '@hooks/useMaps';
import { BASEMAPS } from '@pages/maps/helpers/basemaps';
import ReportButton from '@components/ReportButton';
import CatalogoEntryButton from './CatalogoEntryButton';
import { useAreaUtil } from '@contexts/AreaUtilContext';
import OfrendaContribuciones from './DiaDeMuertos/OfrendaContribuciones';
import Tooltip from '@components/Tooltip';
import { useZenMode } from './ZenMode';

const ENLACE = 'text-[#8936AB] hover:underline hover:text-[#5C2472]';

const ENLACES = [
    { texto: 'OpenStreetMap', href: 'https://www.openstreetmap.org/copyright', copy: true },
    { texto: 'CARTO', href: 'https://carto.com/attributions', copy: true },
    { texto: 'OpenLayers', href: 'https://openlayers.org', copy: true },
    { texto: 'MapLibre', href: 'https://maplibre.org', copy: true },
    { texto: 'Leaflet', href: 'https://leafletjs.com', copy: true },
    { texto: 'GeoServer', href: 'https://geoserver.org', copy: true },
    { texto: 'PostGIS', href: 'https://postgis.net', copy: true },
    { texto: 'Licencias de software', href: `${import.meta.env.BASE_URL}licencias.txt`, copy: false },
    { texto: 'Licencia IIEG 2026', href: LICENCIA_URL, copy: false },
];

const MapAttribution = ({ hideCatalogo = false, origenReporte = 'map_attribution', compact = false, extraRight = null }) => {
    const { margenes } = useAreaUtil();
    const { baseMapId } = useMapsContext();
    const basemapConfig = BASEMAPS[baseMapId];
    const [open, setOpen] = useState(false);
    const iconos = !!useZenMode()?.isZenMode;
    const soloIcono = compact || iconos;

    if (!basemapConfig || basemapConfig.id === 'sin_mapalab') return null;

    return (
        <div
            data-atribucion
            className="fixed bottom-4 right-4 md:bottom-2 md:right-2 z-10 flex items-center gap-2"
            style={{ marginRight: margenes.right, marginBottom: margenes.bottom }}
        >
            <ReportButton variant="floating" label="Reportar problema o sugerencia" extraContext={{ source: origenReporte }} />
            {!hideCatalogo && <CatalogoEntryButton compacto={iconos} />}
            <div className={`${soloIcono ? 'hidden' : 'hidden md:block'} relative`}>
                <OfrendaContribuciones />
                <div className={`flex justify-end rounded-[20px] bg-[#FFFFFF] px-3 py-1 font-[Garet,sans-serif] font-medium text-[12px] leading-[16px] tracking-[0px] shadow-[0px_2px_4px_0px_rgba(0,0,0,0.10)] text-[#6E7477] whitespace-nowrap group transition-all duration-300 ease-in-out cursor-default overflow-hidden`}>
                    <span>Contribuciones ©</span>
                    <span className="max-w-0 opacity-0 group-hover:max-w-[1000px] group-hover:opacity-100 group-hover:ml-1 transition-all duration-300 ease-in-out inline-flex items-center">
                        {ENLACES.map(({ texto, href, copy }, i) => (
                            <span key={texto} className="inline-flex items-center">
                                {i > 0 && <>&nbsp;|&nbsp;</>}
                                {copy && i > 0 && '© '}
                                <a href={href} target="_blank" rel="noopener noreferrer" className={`${ENLACE} ${i > 0 ? 'ml-1' : ''}`}>{texto}</a>
                            </span>
                        ))}
                    </span>
                </div>
            </div>

            <div className={`${soloIcono ? '' : 'md:hidden'} relative`}>
                {open && (
                    <div className="absolute bottom-full right-0 mb-2 rounded-[12px] bg-[#FFFFFF] px-3 py-2 font-[Garet,sans-serif] font-medium text-[11px] leading-[18px] text-[#6E7477] whitespace-nowrap shadow-md">
                        {ENLACES.map(({ texto, href, copy }) => (
                            <a key={texto} href={href} target="_blank" rel="noopener noreferrer" className={`${ENLACE} flex items-center gap-1.5 py-1.5 my-0.5`}>
                                {copy ? `© ${texto}` : texto}
                            </a>
                        ))}
                    </div>
                )}
                {compact && (
                    <button
                        onClick={() => setOpen(prev => !prev)}
                        aria-expanded={open}
                        className="hidden md:block rounded-[20px] bg-[#FFFFFF] px-3 py-1 font-[Garet,sans-serif] font-medium text-[12px] leading-[16px] text-[#6E7477] whitespace-nowrap shadow-[0px_2px_4px_0px_rgba(0,0,0,0.10)]"
                    >
                        Contribuciones ©
                    </button>
                )}
                <Tooltip content="Contribuciones ©" placement="top" delay={300}>
                    <button
                        type="button"
                        onClick={() => setOpen(prev => !prev)}
                        aria-expanded={open}
                        aria-label="Contribuciones"
                        className={`${compact ? 'md:hidden ' : ''}${iconos ? 'md:size-6 ' : ''}size-7 rounded-full bg-[#FFFFFF] flex items-center justify-center shadow-[0px_2px_4px_0px_rgba(0,0,0,0.10)] cursor-pointer`}
                    >
                        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" strokeWidth="2" strokeLinecap="round" className="size-4" aria-hidden="true">
                            <circle cx="12" cy="12" r="9" stroke="var(--color-purple)" />
                            <path d="M14.8 9.4a4 4 0 1 0 0 5.2" stroke="var(--color-orange)" />
                        </svg>
                    </button>
                </Tooltip>
            </div>

            {extraRight}
        </div>
    );
};

export default MapAttribution;
