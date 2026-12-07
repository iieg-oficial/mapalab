import { buildIndex, parseQuery, scoreIndex } from './searchScoring';

let NODES = [];

const hasChildren = (node) => Array.isArray(node.children) && node.children.length > 0;

const nodeTypeOf = (node, depth) => {
    if (node.nodeType) return node.nodeType;
    if (depth === 0) return 'tema';
    if (node.isCategory) return 'category';
    if (node.isLabel) return 'label';
    return 'group';
};

const collect = (node, depth, path, isSearchable, out) => {
    if (!node || !node.id || node.hiddenInMenu) return [];
    if (!hasChildren(node)) return isSearchable(node.id) ? [node.id] : [];
    const label = node.label || '';
    const childPath = label ? [...path, label] : path;
    const layerIds = node.children.flatMap(child => collect(child, depth + 1, childPath, isSearchable, out));
    if (layerIds.length && label) {
        const aliases = node.aliases || [];
        out.push({
            id: node.id,
            label,
            nodeType: nodeTypeOf(node, depth),
            path,
            layerIds: Array.from(new Set(layerIds)),
            nameIndex: buildIndex({ label, aliases }),
            index: buildIndex({ label, aliases, pathLabels: path })
        });
    }
    return layerIds;
};

export const rebuildNodeIndex = (tree, isSearchable) => {
    const out = [];
    if (Array.isArray(tree)) tree.forEach(tema => collect(tema, 0, [], isSearchable, out));
    NODES = out;
    return out;
};

export const findNodeMatches = (keyword, minScore = 10) => {
    if (!keyword || keyword.trim() === '') return [];
    const query = parseQuery(keyword);
    if (!query.words.length) return [];
    const matches = [];
    NODES.forEach(node => {
        if (!scoreIndex(node.nameIndex, query).covered) return;
        const { covered, score, matchedWord } = scoreIndex(node.index, query);
        if (covered > 0 && score >= minScore) {
            matches.push({
                id: node.id,
                label: node.label,
                nodeType: node.nodeType,
                path: node.path,
                layerIds: node.layerIds,
                score,
                covered,
                matchedWord
            });
        }
    });
    return matches.sort((a, b) => b.covered - a.covered || b.score - a.score);
};
