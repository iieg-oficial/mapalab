import Icon from '@components/Icon';
import LayerBadge from '@mapsComponents/LayerBadge';

const SearchLayerRow = ({ layer, isActive, badge, onToggleLayer }) => (
    <button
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
            <LayerBadge badge={badge} />
        </span>
    </button>
);

export default SearchLayerRow;
