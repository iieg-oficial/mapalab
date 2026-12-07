const PieNumeralia = ({ texto, compacto = false }) => {
    const limpio = typeof texto === 'string' ? texto.trim() : '';
    if (!limpio) return null;

    const margen = compacto ? 'mt-2' : 'mt-6';

    return (
        <p className={`text-[10px]/[11px] font-garet font-medium text-[#465055] tracking-normal ${margen}`}>
            {limpio}
        </p>
    );
};

export default PieNumeralia;
