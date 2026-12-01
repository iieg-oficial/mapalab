import { useEffect, useRef } from 'react';
import { resolveTimeStyle } from '../helpers/wmsConfig';
import { buildLayerCqlSegment, isSingleTimeLayer } from '../helpers/layerCqlSegment';
import { useLayers } from '@hooks/useLayers';

const INEGI_LAYER_IDS = ['limite_inegi', 'limite_municipal_inegi'];
const EMPTY_MUNICIPIO_CTX = { active: false, claves: [], nombres: [], bbox: null };

export const useWMSFilterUpdater = ({ mapRef, wmsLayersRef, filters, getFilter, combineCQLFilters, activeLayerIds, municipioContext = EMPTY_MUNICIPIO_CTX }) => {
    const { layers } = useLayers();
    const activeLayerIdsRef = useRef(activeLayerIds);
    activeLayerIdsRef.current = activeLayerIds;
    const municipioContextRef = useRef(municipioContext);
    municipioContextRef.current = municipioContext;
    const layersRef = useRef(layers);
    layersRef.current = layers;

    useEffect(() => {
        if (!mapRef.current || !getFilter) return;

        const isInegiMode = activeLayerIdsRef.current.some(id => INEGI_LAYER_IDS.includes(id));
        const envParam = isInegiMode ? 'geom:geom_inegi' : 'geom:geom_iieg';
        const ctx = municipioContextRef.current;
        const layersTree = layersRef.current;

        requestAnimationFrame(() => {
            wmsLayersRef.current.forEach((layer, key) => {
                const mergedLayers = layer.get('mergedLayers');
                const source = layer.getSource();
                if (!source || !source.updateParams) return;

                let combinedFilter = null;
                let timeValue = undefined;
                let timeStylePattern = null;

                let groups;
                if (mergedLayers && mergedLayers.length > 0) {
                    groups = mergedLayers.map(merged => merged.subLayers);
                } else {
                    const layerWmsConfig = layer.get('wmsConfig');
                    if (!layerWmsConfig) return;
                    groups = [[{ id: key, wmsConfig: layerWmsConfig }]];
                }

                if (groups.length === 1 && isSingleTimeLayer(groups[0])) {
                    const sub = groups[0][0];
                    timeValue = getFilter(sub.id) || undefined;
                    timeStylePattern = sub.wmsConfig.timeStylePattern;
                } else {
                    const segments = groups.map(subLayers => buildLayerCqlSegment({
                        subLayers,
                        layers: layersTree,
                        getFilter,
                        combineCQLFilters,
                        municipioContext: ctx,
                    }));
                    if (!segments.every(f => f === 'INCLUDE')) {
                        combinedFilter = segments.join(';');
                    }
                }

                const currentParams = source.getParams();

                const envChanged = currentParams.ENV !== envParam;

                if (timeValue !== undefined) {
                    const resolvedStyle = resolveTimeStyle(timeStylePattern, timeValue);
                    const timeChanged = currentParams.TIME !== timeValue;
                    const styleChanged = resolvedStyle && currentParams.STYLES !== resolvedStyle;
                    if (timeChanged || styleChanged || envChanged) {
                        const updates = { TIME: timeValue, CQL_FILTER: undefined, ENV: envParam };
                        if (resolvedStyle) updates.STYLES = resolvedStyle;
                        source.updateParams(updates);
                    }
                } else {
                    const newCqlFilter = combinedFilter || undefined;
                    if (currentParams.CQL_FILTER !== newCqlFilter || envChanged) {
                        source.updateParams({ CQL_FILTER: newCqlFilter, TIME: undefined, ENV: envParam });
                        source.refresh();
                    }
                }
            });
        });
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [filters, getFilter, combineCQLFilters, municipioContext]);
};
