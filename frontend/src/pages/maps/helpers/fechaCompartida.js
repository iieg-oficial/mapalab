import { dateColumnOf, getLayerPeriodicity } from '@services/layerMetadataService';

const COLUMNA_LEGADA = /\bfecha\b/g;

export const conColumnaVigente = (cql, columna) => (
    cql && columna && columna !== 'fecha' ? cql.replace(COLUMNA_LEGADA, columna) : cql
);

export const restaurarFechas = ({ fechas, applyFilter, applyDefaultDate }) => {
    fechas.forEach(async ([layerId, cql]) => {
        if (!cql) {
            applyDefaultDate?.(layerId);
            return;
        }
        await getLayerPeriodicity(layerId).catch(() => null);
        applyFilter(layerId, 'date', conColumnaVigente(cql, dateColumnOf(layerId)));
    });
};
