import Icon from '@components/Icon';
import SearchLayerRow from './SearchLayerRow';

const SearchNodeResult = ({ node, layerIndex, activeLayerIds, onToggleLayer }) => {
    const total = node.layers.length;

    return (
        <details className="group/nodo">
            <summary className="list-none [&::-webkit-details-marker]:hidden w-full flex items-start gap-3 px-2 py-1.5 rounded-[8px] transition-colors group/fila cursor-pointer hover:bg-[#FF8300]/10">
                <Icon
                    name="chevron"
                    className="w-3 h-3 shrink-0 mt-1 text-[#465055] -rotate-90 group-open/nodo:rotate-0 motion-safe:transition-transform"
                />
                <span className="flex-1 min-w-0 text-left">
                    <span className="block text-[13px]/[19px] font-garet font-normal tracking-normal text-[#454545] group-hover/fila:text-[#5C2472]">
                        {node.label}
                    </span>
                    {node.path.length > 0 && (
                        <span className="block text-[10px]/[14px] font-garet font-normal tracking-normal text-[#465055] truncate">
                            {node.path.join(' › ')}
                        </span>
                    )}
                </span>
                <span className="shrink-0 text-[11px]/[19px] font-garet font-normal tabular-nums text-[#6E7477]">
                    {total} {total === 1 ? 'capa' : 'capas'}
                </span>
            </summary>
            <div className="pl-5 space-y-0.5">
                {node.layers.map((layer) => (
                    <SearchLayerRow
                        key={layer.id}
                        layer={layer}
                        isActive={activeLayerIds.includes(layer.id)}
                        badge={layerIndex.get(layer.id)?.badge}
                        onToggleLayer={onToggleLayer}
                    />
                ))}
            </div>
        </details>
    );
};

export default SearchNodeResult;
