import { useEffect, useMemo, useRef, useState } from 'react';
import Icon from '@components/Icon';
import Loading from '@components/Loading';
import ScrollContainer from '@components/ScrollContainer';
import PanelHoja from '@components/PanelHoja';
import Segmented from '@components/Segmented';
import Tooltip from '@components/Tooltip';
import { useDebounce } from '@hooks/useDebounce';
import { SCOPE_TYPES, ZMG_LABEL, ZMG_CLAVES } from '@pages/maps/hooks/useMunicipioMode';

const TABS = [
    { id: SCOPE_TYPES.MUNICIPIO, label: 'Municipios', titulo: 'Vista por municipio', tooltip: 'Enfoca el mapa en uno o varios municipios' },
    { id: SCOPE_TYPES.REGION, label: 'Regiones', titulo: 'Vista por región', tooltip: 'Enfoca el mapa en una región del estado' },
    { id: SCOPE_TYPES.ZMG, label: 'ZMG', titulo: 'Vista metropolitana', tooltip: 'Enfoca el mapa en la Zona Metropolitana de Guadalajara' },
];

const normalize = (str) => String(str || '')
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase();

const FUENTE_ZMG = 'https://iieg.gob.mx/ns/wp-content/uploads/2022/03/An%C3%A1lisis-General-del-%C3%81rea-Metropolitana-de-Guadalajara-2020.pdf';

const Opcion = ({ label, detalle, meta, fuente, checked, onSelect, onQuitar, itemRef, multilinea = false, multiple = false }) => (
    <div
        ref={itemRef}
        className={[
            'w-full flex items-center gap-1 rounded-lg transition group',
            checked && !multiple
                ? 'sticky top-0 bottom-0 z-10 bg-[#FFF3E6] shadow-[0_2px_8px_#1A26641A]'
                : checked ? 'bg-[#FFF3E6]' : 'hover:bg-orange/10',
        ].join(' ')}
    >
        <button
            type="button"
            role={multiple ? 'checkbox' : 'radio'}
            aria-checked={checked}
            onClick={onSelect}
            className="flex-1 min-w-0 flex items-center gap-2 px-2 py-1.5 text-left cursor-pointer"
        >
            <span className="flex-1 min-w-0">
                <span className={`block text-[13px]/[19px] font-garet tracking-normal ${multilinea ? '' : 'truncate'} ${checked ? 'text-purple font-bold' : 'text-[#454545] group-hover:text-purple'}`}>
                    {label}
                </span>
                {detalle && (
                    <span className={`block text-[11px]/[15px] font-garet text-gray-500 mt-0.5 ${multilinea ? '' : 'truncate'}`}>{detalle}</span>
                )}
            </span>
            {meta && !checked && (
                <span className="text-[10px] font-garet text-gray-400 tabular-nums shrink-0">{meta}</span>
            )}
        </button>
        {fuente && (
            <Tooltip content={fuente.etiqueta} placement="left" delay={300}>
                <a
                    href={fuente.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    aria-label={fuente.etiqueta}
                    className="size-6 shrink-0 flex items-center justify-center rounded-full hover:bg-white transition"
                >
                    <Icon name="info" className="size-4" />
                </a>
            </Tooltip>
        )}
        {checked && (
            <button
                type="button"
                onClick={onQuitar}
                className="mr-1 size-6 shrink-0 flex items-center justify-center rounded-full text-purple hover:bg-purple hover:text-white transition cursor-pointer"
                aria-label={`Quitar el filtro de ${label}`}
            >
                <Icon name="close" className="size-3.5" />
            </button>
        )}
    </div>
);

const MunicipioFilterPanel = ({ municipioMode, onClose }) => {
    const {
        active, scope, selected, allMunicipios, regiones,
        listLoading, geomLoading, error, loadList, exit, setScope, setMunicipios,
    } = municipioMode;

    const [searchQuery, setSearchQuery] = useState('');
    const [tab, setTab] = useState(() => (
        active && scope?.type ? scope.type : SCOPE_TYPES.MUNICIPIO
    ));
    const debouncedQuery = useDebounce(searchQuery, 300);
    const [busqueda, setBusqueda] = useState('');
    const seleccionadoRef = useRef(null);

    useEffect(() => {
        loadList();
    }, [loadList]);

    useEffect(() => {
        if (!seleccionadoRef.current) return;
        seleccionadoRef.current.scrollIntoView({ block: 'center' });
    }, [allMunicipios, regiones, tab]);

    useEffect(() => {
        setBusqueda(debouncedQuery);
    }, [debouncedQuery]);

    const q = normalize(busqueda);

    const filteredRegiones = useMemo(() => (
        !q ? regiones : regiones.filter(r => normalize(r.nombre).includes(q))
    ), [regiones, q]);
    const filteredMunicipios = useMemo(() => (
        !q ? allMunicipios : allMunicipios.filter(m => normalize(m.nombre).includes(q) || String(m.clave).includes(q))
    ), [allMunicipios, q]);

    const esActivo = (tipo, valor) => {
        if (!active || scope?.type !== tipo) return false;
        if (tipo === SCOPE_TYPES.ZMG) return true;
        if (tipo === SCOPE_TYPES.MUNICIPIO) return (selected || []).includes(String(valor));
        return String(scope.value) === String(valor);
    };

    const alternar = (tipo, valor) => {
        if (tipo === SCOPE_TYPES.MUNICIPIO) {
            const base = active && scope?.type === tipo ? selected : [];
            const clave = String(valor);
            const siguiente = base.includes(clave) ? base.filter(c => c !== clave) : [...base, clave];
            if (siguiente.length === 0) exit();
            else setMunicipios(siguiente);
            return;
        }
        if (esActivo(tipo, valor)) {
            exit();
            return;
        }
        setScope(tipo, valor);
    };

    const multiple = tab === SCOPE_TYPES.MUNICIPIO;
    const variosMunicipios = active && scope?.type === SCOPE_TYPES.MUNICIPIO && (selected || []).length > 1;
    const opcionesTabs = TABS.map(t => ({
        value: t.id,
        label: t.label,
        tooltip: t.tooltip,
        accion: t.id === SCOPE_TYPES.MUNICIPIO && variosMunicipios
            ? { icon: 'eliminar', etiqueta: 'Quitar todos los municipios', onClick: exit }
            : undefined,
    }));

    const opciones = useMemo(() => {
        if (tab === SCOPE_TYPES.ZMG) {
            return [{
                key: ZMG_LABEL,
                label: 'ZMG — Zona Metropolitana de Guadalajara',
                detalle: `Guadalajara, Zapopan, Tlaquepaque, Tonalá y ${ZMG_CLAVES.length - 4} municipios más`,
                valor: ZMG_LABEL,
                fuente: { url: FUENTE_ZMG, etiqueta: 'Son 10 municipios según el Análisis General del Área Metropolitana de Guadalajara 2020 del IIEG' },
            }];
        }
        if (tab === SCOPE_TYPES.REGION) {
            return filteredRegiones.map(r => ({
                key: r.nombre, label: r.nombre, meta: `${r.claves.length} mun.`, valor: r.nombre,
            }));
        }
        return filteredMunicipios.map(m => ({
            key: String(m.clave), label: m.nombre, meta: String(m.clave), valor: String(m.clave),
        }));
    }, [tab, filteredRegiones, filteredMunicipios]);

    const primerActivo = opciones.find(op => esActivo(tab, op.valor))?.valor;

    const buscable = tab !== SCOPE_TYPES.ZMG;

    return (
        <PanelHoja
            titulo={TABS.find(t => t.id === tab)?.titulo}
            onCerrar={onClose}
            etiquetaCerrar="Cerrar el selector"
            className="flex-1 min-h-0"
        >
            <div className="shrink-0 pt-3 pb-3">

                {buscable && (
                    <div className="relative mb-3">
                        <input
                            type="text"
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            onKeyDown={(e) => { if (e.key === 'Enter') setBusqueda(searchQuery); }}
                            placeholder={tab === SCOPE_TYPES.REGION ? 'Buscar región' : 'Buscar municipio'}
                            className="
                            w-full py-4 pl-4 pr-14 border-none bg-[#EAEFFA] rounded-lg
                            text-[13px]/[19px] text-purple font-garet font-normal tracking-normal
                            placeholder:text-[#191919] placeholder:font-garet placeholder:font-normal placeholder:text-[13px]/[19px]
                            focus:outline-purple transition-colors
                        "
                        />
                        <button
                            type="button"
                            onClick={() => setBusqueda(searchQuery)}
                            className="absolute right-0 top-1/2 -translate-y-1/2 h-full w-12.75 bg-purple-deep rounded-r-lg flex items-center justify-center"
                            aria-label="Buscar"
                        >
                            {(listLoading || geomLoading)
                                ? <Loading visible={true} size="w-5 h-5" border="border-2" color="border-white" />
                                : <Icon name="searchInput" />}
                        </button>
                    </div>
                )}

                <Segmented
                    variant="panel"
                    ariaLabel="Tipo de selección"
                    options={opcionesTabs}
                    value={tab}
                    onChange={setTab}
                />
            </div>

            {error && (
                <div className="mb-3 text-center py-3 px-2">
                    <p className="text-[13px]/[19px] font-garet font-medium text-graphite">
                        No se pudo cargar la información
                    </p>
                    <p className="text-[11px]/[16px] font-garet font-normal text-[#6E7477] mt-1 wrap-break-word">
                        {error.message || 'Error desconocido'}
                    </p>
                </div>
            )}

            <div className="relative flex flex-1 min-h-0 bg-white rounded-[7px] p-2">
                <ScrollContainer className="flex-1 min-h-0" showMask={false}>
                    {allMunicipios.length === 0 && !error && (
                        <div className="flex justify-center py-6">
                            <Loading visible={true} size="w-6 h-6" border="border-2" />
                        </div>
                    )}
                    {opciones.length === 0 && allMunicipios.length > 0 && !listLoading && !error && (
                        <div className="text-center py-6">
                            <p className="text-[13px]/[19px] font-garet font-medium text-graphite">
                                Sin coincidencias para <span className="font-bold text-purple">&quot;{busqueda}&quot;</span>
                            </p>
                        </div>
                    )}
                    <div role={multiple ? 'group' : 'radiogroup'} aria-label={TABS.find(t => t.id === tab)?.label} className="space-y-0.5">
                        {opciones.map(op => {
                            const checked = esActivo(tab, op.valor);
                            return (
                                <Opcion
                                    key={op.key}
                                    label={op.label}
                                    detalle={op.detalle}
                                    meta={op.meta}
                                    fuente={op.fuente}
                                    checked={checked}
                                    itemRef={op.valor === primerActivo ? seleccionadoRef : null}
                                    multilinea={tab === SCOPE_TYPES.ZMG}
                                    multiple={multiple}
                                    onSelect={() => alternar(tab, op.valor)}
                                    onQuitar={multiple ? () => alternar(tab, op.valor) : exit}
                                />
                            );
                        })}
                    </div>
                </ScrollContainer>
            </div>
        </PanelHoja>
    );
};

export default MunicipioFilterPanel;
