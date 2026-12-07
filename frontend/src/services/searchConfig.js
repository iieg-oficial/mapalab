import { buildAutoTerms } from './searchTerms';
import { buildIndex, parseQuery, scoreIndex } from './searchScoring';
import { rebuildNodeIndex } from './searchNodes';

export { findNodeMatches } from './searchNodes';

const buildLeaf = (leaf, tema, temaLabel, subtema, subtemaLabel, pathLabels) => {
    const searchMeta = leaf.searchMeta || {};
    const label = leaf.label || leaf.id || '';
    if (!label) return null;
    const manualTags = searchMeta.tags || [];
    const aliases = leaf.aliases || [];
    return {
        config: {
            tema: tema || '',
            temaLabel: temaLabel || '',
            subtema: subtema || tema || '',
            subtemaLabel: subtemaLabel || temaLabel || '',
            label,
            searchableFields: searchMeta.searchableFields || [],
            hasMunicipio: searchMeta.hasMunicipio || false,
            hasDireccion: searchMeta.hasDireccion || false,
            municipioField: searchMeta.municipioField || 'municipio',
            direccionField: searchMeta.direccionField || 'direccion',
            tags: Array.from(new Set([...manualTags, ...buildAutoTerms(leaf, pathLabels)]))
        },
        index: buildIndex({ label, tags: manualTags, aliases, pathLabels })
    };
};

let SEARCH_INDEX = {};

const processLayerTree = (layer, tema, temaLabel, subtema, subtemaLabel, pathLabels = [temaLabel], indexOut = {}) => {
    const result = {};
    if (!layer || !layer.id || layer.hiddenInMenu) return result;
    const hasChildren = Array.isArray(layer.children) && layer.children.length > 0;

    if (!hasChildren) {
        if (!layer.wmsConfig) return result;
        const built = buildLeaf(layer, tema, temaLabel, subtema, subtemaLabel, pathLabels.filter(Boolean));
        if (built) {
            result[layer.id] = built.config;
            indexOut[layer.id] = built.index;
        }
        return result;
    }

    layer.children.forEach(child => {
        if (!child || !child.id || child.hiddenInMenu) return;
        const childHasChildren = Array.isArray(child.children) && child.children.length > 0;
        if (childHasChildren) {
            Object.assign(result, processLayerTree(
                child, tema, temaLabel, child.id, child.label, [...pathLabels, child.label], indexOut
            ));
        } else if (child.wmsConfig) {
            const built = buildLeaf(child, tema, temaLabel, subtema, subtemaLabel, pathLabels.filter(Boolean));
            if (built) {
                result[child.id] = built.config;
                indexOut[child.id] = built.index;
            }
        }
    });
    return result;
};

let SEARCH_CONFIG = {};

export const rebuildSearchConfig = (tree) => {
    const config = {};
    const index = {};
    if (Array.isArray(tree)) {
        tree.forEach(temaLayer => {
            Object.assign(config, processLayerTree(
                temaLayer, temaLayer.id, temaLayer.label, undefined, undefined, [temaLayer.label], index
            ));
        });
    }
    SEARCH_CONFIG = config;
    SEARCH_INDEX = index;
    rebuildNodeIndex(tree, id => id in config);
    return config;
};

export const getSearchConfig = (layerId) => {
    return SEARCH_CONFIG[layerId] || null;
};

export const getAllLayerIds = () => {
    return Object.keys(SEARCH_CONFIG);
};

export const getLayersWithMunicipioSearch = () => {
    return Object.entries(SEARCH_CONFIG)
        .filter(([, config]) => config.hasMunicipio)
        .map(([id, config]) => ({ id, ...config }));
};

export const getLayersWithDireccionSearch = () => {
    return Object.entries(SEARCH_CONFIG)
        .filter(([, config]) => config.hasDireccion)
        .map(([id, config]) => ({ id, ...config }));
};

export const getThemes = () => {
    const themes = new Set();
    Object.values(SEARCH_CONFIG).forEach(config => {
        themes.add(JSON.stringify({ id: config.tema, label: config.temaLabel }));
    });
    return Array.from(themes).map(t => JSON.parse(t));
};

export const getSubthemesByTheme = (temaId) => {
    const subtemas = {};
    Object.entries(SEARCH_CONFIG).forEach(([layerId, config]) => {
        if (config.tema === temaId) {
            if (!subtemas[config.subtema]) {
                subtemas[config.subtema] = {
                    label: config.subtemaLabel,
                    layers: []
                };
            }
            subtemas[config.subtema].layers.push({
                id: layerId,
                label: config.label
            });
        }
    });
    return subtemas;
};

export const isLayerSearchable = (layerId) => {
    return layerId in SEARCH_CONFIG;
};

const rankLayers = (keyword, minScore) => {
    const query = parseQuery(keyword);
    if (!query.words.length) return [];
    const matches = [];
    Object.entries(SEARCH_CONFIG).forEach(([layerId, config]) => {
        const index = SEARCH_INDEX[layerId];
        if (!config || !config.label || !index) return;
        const { covered, score, matchedWord } = scoreIndex(index, query);
        if (covered > 0 && score >= minScore) {
            matches.push({
                layerId,
                tema: config.tema,
                subtema: config.subtema,
                label: config.label,
                score,
                covered,
                matchedWord
            });
        }
    });
    return matches.sort((a, b) => b.covered - a.covered || b.score - a.score);
};

export const findBestMatch = (keyword) => {
    if (!keyword || keyword.trim() === '') return null;
    const [best] = rankLayers(keyword, 1);
    return best
        ? { layerId: best.layerId, tema: best.tema, subtema: best.subtema, score: best.score }
        : null;
};

export const findAllMatches = (keyword, minScore = 10) => {
    if (!keyword || keyword.trim() === '') return [];
    return rankLayers(keyword, minScore);
};
