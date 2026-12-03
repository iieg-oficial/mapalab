import { useMemo } from 'react';
import { useLayers } from '@hooks/useLayers';
import { buildLayerIndex } from '@pages/maps/helpers/badgeHelpers';
import Icon from '@components/Icon';
import ScrollContainer from '@components/ScrollContainer';
import LayerBadge from '@mapsComponents/LayerBadge';

const SearchResults = ({ query, groups, count, onToggleLayer, activeLayerIds = [], closeButton }) => {
    const { layers } = useLayers();
    const layerIndex = useMemo(() => buildLayerIndex(layers), [layers]);

    return (
        <div className={`pt-6 ${count > 0 ? 'pb-2' : 'pb-6'} px-4 w-full`}>
            <div className="flex items-center justify-between gap-3">
                <h3 className="block text-[18px]/[28px] font-garet font-bold text-[#5C2472] tracking-normal">
                    {count > 0
                        ? <>{count} {count === 1 ? 'resultado' : 'resultados'} para <span className="break-all">"{query}"</span></>
                        : 'Buscador'}
                </h3>
                {closeButton}
            </div>

            {count === 0 && (
                <div className="mt-4 text-center py-6">
                    <p className="text-[13px]/[19px] font-garet font-medium text-[#465055]">
                        No se encontraron resultados para <span className="font-bold text-[#5C2472]">"{query}"</span>
                    </p>
                    <p className="text-[11px]/[16px] font-garet font-normal text-[#6E7477] mt-1">
                        Intenta con otro término de búsqueda
                    </p>
                </div>
            )}

            {count > 0 && (
                <div className="relative mt-4 bg-white rounded-[7px] p-2">
                    <ScrollContainer className="max-h-100 space-y-3">
                        {groups.map((group) => (
                            <div key={group.key} className="space-y-1">
                                <div className="text-[10px]/[11px] font-garet font-normal tracking-normal text-[#465055] px-1">
                                    {group.temaLabel} / {group.subtemaLabel}
                                </div>
                                <div className="space-y-0.5">
                                    {group.layers.map((layer) => {
                                        const isActive = activeLayerIds.includes(layer.id);
                                        return (
                                            <button
                                                key={layer.id}
                                                type="button"
                                                onClick={() => onToggleLayer(layer.id, !isActive)}
                                                className="w-full flex items-center justify-start gap-3 px-2 py-1.5 rounded-[8px] transition-all group cursor-pointer hover:bg-[#FF8300]/10"
                                            >
                                                <Icon name="check" state={isActive ? 'normal' : 'active'} className="w-3 h-3 shrink-0" />
                                                <span
                                                    className={`
                                                        text-[13px]/[19px] font-garet font-normal text-left tracking-normal inline-flex items-center gap-1.5 flex-wrap
                                                        ${isActive ? 'text-[#5C2472] font-bold' : 'text-[#454545] group-hover:text-[#5C2472]'}
                                                    `}
                                                >
                                                    {layer.label}
                                                    <LayerBadge badge={layerIndex.get(layer.id)?.badge} />
                                                </span>
                                            </button>
                                        );
                                    })}
                                </div>
                            </div>
                        ))}
                    </ScrollContainer>
                </div>
            )}
        </div>
    );
};

export default SearchResults;
