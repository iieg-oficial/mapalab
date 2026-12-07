import ResumenLados from './ResumenLados';
import PieNumeralia from '../LayerDetailModal/components/PieNumeralia';

const ResumenSwipe = ({ lado, metadata, metadataOtro }) => (
    <div>
        <ResumenLados lado={lado} metadata={metadata} metadataOtro={metadataOtro} />
        <PieNumeralia texto={metadata?.nombre_pie_numeralia ?? metadataOtro?.nombre_pie_numeralia} compacto />
    </div>
);

export default ResumenSwipe;
