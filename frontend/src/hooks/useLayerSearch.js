import { useState, useEffect } from 'react';
import { getSearchConfig, findNodeMatches } from '@services/searchConfig';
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

const MAX_NODES = 5;

const toNode = (match) => ({
    id: match.id,
    label: match.label,
    path: match.path,
    layers: match.layerIds.map((id) => ({ id, label: getSearchConfig(id)?.label || id }))
});

export const useLayerSearch = (query) => {
    const [layerIds, setLayerIds] = useState([]);
    const [nodes, setNodes] = useState([]);
    const [isLoading, setIsLoading] = useState(false);

    useEffect(() => {
        if (!query) {
            setLayerIds([]);
            setNodes([]);
            setIsLoading(false);
            return undefined;
        }
        let cancelled = false;
        setIsLoading(true);
        searchGlobal(query, { includeLayerNames: true, includeLayerData: false, minScore: 10 })
            .then((results) => {
                if (cancelled) return;
                const ids = results.layerMatches.map((m) => m.layerId);
                const nodeMatches = findNodeMatches(query, 10).slice(0, MAX_NODES);
                const reached = new Set([...ids, ...nodeMatches.flatMap((n) => n.layerIds)]);
                setLayerIds(ids);
                setNodes(nodeMatches.map(toNode));
                trackLayerSearch(query, reached.size);
            })
            .catch(() => {
                if (cancelled) return;
                setLayerIds([]);
                setNodes([]);
            })
            .finally(() => {
                if (!cancelled) setIsLoading(false);
            });
        return () => { cancelled = true; };
    }, [query]);

    const groups = groupLayers(layerIds);
    const count = groups.reduce((total, group) => total + group.layers.length, 0);

    return { groups, nodes, count, isLoading };
};
