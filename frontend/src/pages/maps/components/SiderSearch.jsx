import { useState, useEffect, useRef } from 'react';
import { useDebounce } from '@hooks/useDebounce';
import { useSearch } from '@contexts/SearchContext';
import { useSider } from '@contexts/SiderContext';
import { useLayerSearch } from '@hooks/useLayerSearch';
import Icon from '@components/Icon';
import Loading from '@components/Loading';
import Panel from '@components/Panel';
import Tooltip from '@components/Tooltip';
import { useIsNonProd } from '@hooks/useDevTools';
import { useAsistente } from '@pages/maps/hooks/useAsistente';
import MobileMenu, { MobileMenuCloseButton } from './MobileMenu';
import SearchResults from './SearchResults';
import AsistentePanel, { IconoAsistente } from './AsistentePanel';
import { ATAJO_BUSCADOR, hayCampoOcupado } from '../helpers/atajoBuscador';

const SiderSearch = ({
    isExpanded,
    treatAsMobile,
    focusRequest,
    onFocusChange,
    onToggleLayer,
    activeLayerIds
}) => {
    const { initialSearchQuery, consumeInitialQuery } = useSearch();
    const [query, setQuery] = useState('');
    const [dismissed, setDismissed] = useState(false);
    const [seleccionado, setSeleccionado] = useState(false);
    const [enfocado, setEnfocado] = useState(false);
    const [modoAsistente, setModoAsistente] = useState(false);
    const betaActivo = useIsNonProd();
    const asistente = useAsistente();
    const debouncedQuery = useDebounce(query, 500);
    const { groups, count, isLoading } = useLayerSearch(modoAsistente ? '' : debouncedQuery);
    const inputRef = useRef(null);
    const wrapperRef = useRef(null);
    const pendingFocusRef = useRef(false);
    const handledRequestRef = useRef(0);
    const autoFocusRef = useRef(false);
    const wasExpandedRef = useRef(isExpanded);
    const { lockMode } = useSider();

    useEffect(() => {
        if (initialSearchQuery) {
            setQuery(initialSearchQuery);
            autoFocusRef.current = false;
            setDismissed(false);
            consumeInitialQuery();
        }
    }, [initialSearchQuery, consumeInitialQuery]);

    useEffect(() => {
        const justExpanded = isExpanded && !wasExpandedRef.current;
        wasExpandedRef.current = isExpanded;
        const requested = pendingFocusRef.current || focusRequest !== handledRequestRef.current;
        const input = inputRef.current;
        if (!justExpanded || requested || treatAsMobile || lockMode === 'expanded' || !input) return;
        if (hayCampoOcupado(input)) return;
        autoFocusRef.current = true;
        input.focus({ preventScroll: true });
    }, [isExpanded, focusRequest, treatAsMobile, lockMode]);

    useEffect(() => {
        if (focusRequest !== handledRequestRef.current) {
            handledRequestRef.current = focusRequest;
            pendingFocusRef.current = true;
        }
        if (pendingFocusRef.current && isExpanded && inputRef.current) {
            pendingFocusRef.current = false;
            autoFocusRef.current = false;
            inputRef.current.focus({ preventScroll: true });
            inputRef.current.select();
        }
    }, [focusRequest, isExpanded]);

    const onFocusChangeRef = useRef(onFocusChange);
    useEffect(() => {
        onFocusChangeRef.current = onFocusChange;
    }, [onFocusChange]);

    useEffect(() => {
        if (!isExpanded) onFocusChangeRef.current(false);
    }, [isExpanded]);

    useEffect(() => () => onFocusChangeRef.current(false), []);

    const keepOpen = () => {
        autoFocusRef.current = false;
        setSeleccionado(true);
        onFocusChange(true);
    };

    const handleChange = (e) => {
        keepOpen();
        setQuery(e.target.value);
        setDismissed(false);
    };

    const handleClear = () => {
        setQuery('');
        keepOpen();
        inputRef.current?.focus({ preventScroll: true });
    };

    const handleClose = () => setDismissed(true);

    const palabras = query.trim().split(/\s+/).filter(Boolean).length;
    const puedePreguntar = betaActivo && query.trim().length >= 2;

    const enviarAsistente = () => {
        setModoAsistente(true);
        setDismissed(true);
        asistente.preguntar(query.trim());
    };

    const salirAsistente = () => {
        asistente.salir();
        setModoAsistente(false);
        setDismissed(false);
        inputRef.current?.focus({ preventScroll: true });
    };

    const handleKeyDown = (e) => {
        keepOpen();
        if (e.key !== 'Enter' || !betaActivo || e.nativeEvent.isComposing) return;
        if (modoAsistente ? query.trim().length >= 2 : palabras >= 3) {
            e.preventDefault();
            enviarAsistente();
        }
    };

    if (!isExpanded) return null;

    const showPanel = !modoAsistente && !!debouncedQuery && !dismissed && !(isLoading && count === 0);
    const results = (closeButton) => (
        <SearchResults
            query={debouncedQuery}
            groups={groups}
            count={count}
            onToggleLayer={onToggleLayer}
            activeLayerIds={activeLayerIds}
            closeButton={closeButton}
        />
    );

    return (
        <div className="px-3 pb-3 mt-3">
            <div ref={wrapperRef} className="group relative">
                <input
                    ref={inputRef}
                    id="buscador-capas"
                    type="text"
                    value={query}
                    onChange={handleChange}
                    onFocus={() => { setEnfocado(true); setDismissed(false); setSeleccionado(!autoFocusRef.current); onFocusChange(!autoFocusRef.current); }}
                    onPointerDown={keepOpen}
                    onKeyDown={handleKeyDown}
                    onBlur={() => { setEnfocado(false); setSeleccionado(false); onFocusChange(false); }}
                    placeholder={`¿Qué quieres buscar? (${ATAJO_BUSCADOR})`}
                    autoComplete="off"
                    aria-label="Buscar capas"
                    className={`
                        w-full py-4 pl-14 pr-[72px] border-none bg-[#F9FBFF] rounded-[8px]
                        text-[13px]/[19px] text-[#5C2472] font-garet font-normal tracking-normal
                        placeholder:text-[#191919] placeholder:font-garet placeholder:font-normal placeholder:text-[13px]/[19px]
                        transition-colors ${seleccionado ? 'focus:outline-[#5C2472]' : 'outline-none'}
                    `}
                />
                <div className="absolute right-2 top-1/2 -translate-y-1/2 flex items-center">
                    {query && (
                        <button
                            type="button"
                            onClick={modoAsistente ? salirAsistente : handleClear}
                            aria-label={modoAsistente ? 'Salir del asistente' : 'Limpiar búsqueda'}
                            className="size-8 flex items-center justify-center text-[#703088]/70 hover:text-[#703088] transition-colors cursor-pointer"
                        >
                            <Icon name="close" className="size-4" />
                        </button>
                    )}
                    {puedePreguntar && (
                        <Tooltip content="Preguntar al asistente (Enter con 3 palabras o más)" placement="top" delay={300}>
                            <button
                                type="button"
                                onClick={enviarAsistente}
                                aria-label="Preguntar al asistente"
                                aria-pressed={modoAsistente}
                                className="size-8 flex items-center justify-center rounded-full text-[#703088] hover:bg-[#703088]/10 transition-colors cursor-pointer"
                            >
                                <IconoAsistente className="size-4" />
                            </button>
                        </Tooltip>
                    )}
                </div>
                <button
                    type="button"
                    tabIndex={-1}
                    aria-label="Buscar"
                    onClick={() => inputRef.current?.focus({ preventScroll: true })}
                    className="
                        absolute left-0 top-1/2 -translate-y-1/2 h-full w-14 rounded-l-[8px]
                        flex items-center justify-center text-[#703088] cursor-pointer
                    "
                >
                    {isLoading
                        ? <Loading visible={true} size="w-5 h-5" border="border-2" color="border-[#703088]" />
                        : <Icon name="searchLayer" state={enfocado ? 'hover' : 'normal'} className="size-8" />}
                </button>
            </div>

            {modoAsistente && <AsistentePanel {...asistente} onDeshacer={asistente.deshacer} />}

            {treatAsMobile ? (
                <MobileMenu open={showPanel} onClose={handleClose} registerInSider={true}>
                    {results(<MobileMenuCloseButton onClick={handleClose} />)}
                </MobileMenu>
            ) : (
                <Panel
                    open={showPanel}
                    onClose={handleClose}
                    anchorRef={wrapperRef}
                    variant="menu"
                    closeOnEscape={true}
                    registerInSider={true}
                    hideHeader={true}
                    width="w-88"
                    maxHeight="max-h-200"
                    noPadding={true}
                    className="border-none"
                    shadow="shadow-none"
                    offset={10}
                    placement="right-start"
                    rounded="rounded-r-2xl"
                    bg="bg-[#F9FBFF] shadow-[0_5px_20px_#1A26641A]"
                >
                    {results(<MobileMenuCloseButton onClick={handleClose} />)}
                </Panel>
            )}
        </div>
    );
};

export default SiderSearch;
