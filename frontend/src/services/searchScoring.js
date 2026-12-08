import { tokenize, variants, sharesVariant, GENERIC } from './searchTerms';

const WEIGHTS = { label: 5, tags: 5, aliases: 5, path: 2 };
const KIND = { exact: 10, prefix: 6, typo: 5 };
const MIN_PREFIX = 3;
const MIN_TYPO = 5;
const TYPO_RATIO = 0.8;
const PHRASE_EXACT_BONUS = 40;
const PHRASE_PART_BONUS = 20;

export const similarity = (a, b) => {
    if (a.length === 0) return b.length === 0 ? 1 : 0;
    if (b.length === 0) return 0;
    let prev = Array.from({ length: a.length + 1 }, (_, i) => i);
    for (let j = 1; j <= b.length; j++) {
        const row = [j];
        for (let i = 1; i <= a.length; i++) {
            const cost = a[i - 1] === b[j - 1] ? 0 : 1;
            row[i] = Math.min(row[i - 1] + 1, prev[i] + 1, prev[i - 1] + cost);
        }
        prev = row;
    }
    return 1 - prev[a.length] / Math.max(a.length, b.length);
};

const toField = (weight, texts) => {
    const words = new Set();
    texts.forEach(text => tokenize(text).forEach(word => words.add(word)));
    return { weight, words: Array.from(words) };
};

export const buildIndex = ({ label, tags = [], aliases = [], pathLabels = [] }) => ({
    fields: [
        toField(WEIGHTS.label, [label]),
        toField(WEIGHTS.tags, tags),
        toField(WEIGHTS.aliases, aliases),
        toField(WEIGHTS.path, pathLabels)
    ],
    phrase: tokenize(label, { keepStopwords: true }).join(' ')
});

export const parseQuery = (keyword) => {
    const all = tokenize(keyword, { keepStopwords: true });
    const kept = tokenize(keyword);
    const words = (kept.length ? kept : all).map(raw => ({ raw, forms: variants(raw) }));
    return { words, phrase: all.join(' ') };
};

const wordKind = (query, word) => {
    if (sharesVariant(query.raw, word)) return KIND.exact;
    if (query.raw.length >= MIN_PREFIX
        && Array.from(query.forms).some(f => f.length >= MIN_PREFIX && word.startsWith(f))) {
        return KIND.prefix;
    }
    return 0;
};

const typoKind = (query, word) => {
    if (query.raw.length < MIN_TYPO || word.length < 4) return 0;
    if (Math.abs(query.raw.length - word.length) > 2) return 0;
    return similarity(query.raw, word) >= TYPO_RATIO ? KIND.typo : 0;
};

const bestForWord = (query, fields, kindOf) => {
    let best = 0;
    fields.forEach(({ weight, words }) => {
        words.forEach(word => {
            const points = weight * kindOf(query, word);
            if (points > best) best = points;
        });
    });
    return best;
};

const phraseBonus = (index, phrase, wordCount) => {
    if (!phrase || !index.phrase) return 0;
    if (index.phrase === phrase) return PHRASE_EXACT_BONUS;
    if (wordCount > 1 && ` ${index.phrase} `.includes(` ${phrase} `)) return PHRASE_PART_BONUS;
    return 0;
};

export const scoreIndex = (index, query) => {
    let covered = 0;
    let score = 0;
    let matchedWord = null;
    query.words.forEach(word => {
        let points = bestForWord(word, index.fields, wordKind);
        if (!points) points = bestForWord(word, index.fields, typoKind);
        if (Array.from(word.forms).some(form => GENERIC.has(form))) {
            points = Math.min(points, WEIGHTS.path * KIND.exact);
        }
        if (points) {
            covered += 1;
            score += points;
            if (!matchedWord) matchedWord = word.raw;
        }
    });
    if (covered) score += phraseBonus(index, query.phrase, query.words.length);
    return { covered, score, matchedWord };
};
