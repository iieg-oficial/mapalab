export const STOPWORDS = new Set([
    'a', 'al', 'de', 'del', 'e', 'el', 'en', 'la', 'las', 'lo', 'los', 'o', 'para', 'por',
    'que', 'u', 'un', 'una', 'unas', 'unos', 'y', 'se', 'su', 'sus'
]);

const SYNONYMS = { centro: ['establecimiento'] };
export const GENERIC = new Set(['centro']);

export const normalize = (text) => {
    if (!text) return '';
    return String(text)
        .toLowerCase()
        .normalize('NFD')
        .replace(/[̀-ͯ]/g, '')
        .replace(/[^a-z0-9]+/g, ' ')
        .trim();
};

export const tokenize = (text, { keepStopwords = false } = {}) => {
    const words = normalize(text).split(' ').filter(Boolean);
    return keepStopwords ? words : words.filter(word => !STOPWORDS.has(word));
};

export const variants = (word) => {
    const forms = new Set([word]);
    if (word.length > 3 && word.endsWith('s')) forms.add(word.slice(0, -1));
    if (word.length > 4 && word.endsWith('es')) forms.add(word.slice(0, -2));
    if (word.length > 4 && word.endsWith('ces')) forms.add(`${word.slice(0, -3)}z`);
    Array.from(forms).forEach(form => (SYNONYMS[form] || []).forEach(synonym => forms.add(synonym)));
    return forms;
};

export const buildAutoTerms = (leaf, pathLabels = []) => {
    const texts = [leaf?.label, ...(leaf?.aliases || []), ...pathLabels];
    const terms = new Set();
    texts.forEach(text => tokenize(text).forEach(word => terms.add(word)));
    return Array.from(terms);
};

export const sharesVariant = (a, b) => {
    const other = variants(b);
    return Array.from(variants(a)).some(form => other.has(form));
};

export const tokensMatch = (queryTokens, textTokens) => queryTokens.every(token => {
    const forms = variants(token);
    return textTokens.some(word => sharesVariant(token, word)
        || (token.length >= 2 && word.startsWith(token))
        || Array.from(forms).some(form => form.length >= 3 && word.startsWith(form)));
});
