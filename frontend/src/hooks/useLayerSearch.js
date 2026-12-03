import { useState, useEffect } from 'react';
import { getSearchConfig } from '@services/searchConfig';
import { searchGlobal } from '@services/searchService';
import { trackLayerSearch } from '@services/analyticsService';

const groupLayers = (layerIds) => {
    const grouped = {};
    layerIds.forEach((layerId) => {
        const config = getSearchConfig(layerId);
        if (!config) return;
        const temaLabel = config.temaLabel || 'Otros';
        const subtemaLabel = config.subtemaLabel || 'General';
        const key = `${temaLabel}|||${subtemaLabel}`;
        if (!grouped[key]) grouped[key] = { key, temaLabel, subtemaLabel, layers: [] };
        grouped[key].layers.push({ id: layerId, label: config.label || layerId });
    });
    return Object.values(grouped);
};

export const useLayerSearch = (query) => {
    const [layerIds, setLayerIds] = useState([]);
    const [isLoading, setIsLoading] = useState(false);

    useEffect(() => {
        if (!query) {
            setLayerIds([]);
            setIsLoading(false);
            return undefined;
        }
        let cancelled = false;
        setIsLoading(true);
        searchGlobal(query, { includeLayerNames: true, includeLayerData: false, minScore: 10 })
            .then((results) => {
                if (cancelled) return;
                const matches = results.layerMatches;
                setLayerIds(matches.map((m) => m.layerId));
                if (matches.length > 0) trackLayerSearch(query);
            })
            .catch(() => {
                if (!cancelled) setLayerIds([]);
            })
            .finally(() => {
                if (!cancelled) setIsLoading(false);
            });
        return () => { cancelled = true; };
    }, [query]);

    const groups = groupLayers(layerIds);
    const count = groups.reduce((total, group) => total + group.layers.length, 0);

    return { groups, count, isLoading };
};
