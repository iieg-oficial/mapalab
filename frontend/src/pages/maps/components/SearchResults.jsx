import { useMemo } from 'react';
import { useLayers } from '@hooks/useLayers';
import { buildLayerIndex } from '@pages/maps/helpers/badgeHelpers';
import ScrollContainer from '@components/ScrollContainer';
import SearchLayerRow from './SearchLayerRow';
import SearchNodeResult from './SearchNodeResult';

const SearchResults = ({ query, groups, nodes = [], count, onToggleLayer, activeLayerIds = [], closeButton }) => {
    const { layers } = useLayers();
    const layerIndex = useMemo(() => buildLayerIndex(layers), [layers]);
    const total = count + nodes.length;

    return (
        <div className={`pt-6 ${total > 0 ? 'pb-2' : 'pb-6'} px-4 w-full`}>
            <div className="flex items-center justify-between gap-3">
                <h3 className="block text-[18px]/[28px] font-garet font-bold text-[#5C2472] tracking-normal">
                    {total > 0
                        ? <>{total} {total === 1 ? 'resultado' : 'resultados'} para <span className="break-all">"{query}"</span></>
                        : 'Buscador'}
                </h3>
                {closeButton}
            </div>

            {total === 0 && (
                <div className="mt-4 text-center py-6">
                    <p className="text-[13px]/[19px] font-garet font-medium text-[#465055]">
                        No se encontraron resultados para <span className="font-bold text-[#5C2472]">"{query}"</span>
                    </p>
                    <p className="text-[11px]/[16px] font-garet font-normal text-[#6E7477] mt-1">
                        Intenta con otro término de búsqueda
                    </p>
                </div>
            )}

            {total > 0 && (
                <div className="relative mt-4 bg-white rounded-[7px] p-2">
                    <ScrollContainer className="max-h-100 space-y-3">
                        {nodes.length > 0 && (
                            <div className="space-y-0.5">
                                {nodes.map((node) => (
                                    <SearchNodeResult
                                        key={node.id}
                                        node={node}
                                        layerIndex={layerIndex}
                                        activeLayerIds={activeLayerIds}
                                        onToggleLayer={onToggleLayer}
                                    />
                                ))}
                            </div>
                        )}
                        {groups.map((group) => (
                            <div key={group.key} className="space-y-1">
                                <div className="text-[10px]/[11px] font-garet font-normal tracking-normal text-[#465055] px-1">
                                    {group.temaLabel} / {group.subtemaLabel}
                                </div>
                                <div className="space-y-0.5">
                                    {group.layers.map((layer) => (
                                        <SearchLayerRow
                                            key={layer.id}
                                            layer={layer}
                                            isActive={activeLayerIds.includes(layer.id)}
                                            badge={layerIndex.get(layer.id)?.badge}
                                            onToggleLayer={onToggleLayer}
                                        />
                                    ))}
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
