import { describe, it, expect } from 'vitest';
import { buildIndex, parseQuery, scoreIndex } from '@services/searchScoring';

const ESTABLECIMIENTOS = ['Salud', 'Establecimientos de salud', 'Primer nivel'];

const CAPAS = {
    cij: buildIndex({ label: 'Centros de Integración Juvenil', pathLabels: ESTABLECIMIENTOS }),
    ss: buildIndex({ label: 'Secretaría de Salud', pathLabels: ESTABLECIMIENTOS }),
    imss: buildIndex({ label: 'IMSS', pathLabels: ESTABLECIMIENTOS }),
    carencia: buildIndex({ label: 'Carencia por acceso a los servicios de salud (%)', pathLabels: ['Salud'] })
};

const ordenar = (texto) => {
    const query = parseQuery(texto);
    return Object.entries(CAPAS)
        .map(([id, index]) => ({ id, ...scoreIndex(index, query) }))
        .filter(r => r.covered)
        .sort((a, b) => b.covered - a.covered || b.score - a.score)
        .map(r => r.id);
};

describe('ranking de centros de salud', () => {
    it('pone primero a la Secretaría de Salud', () => {
        expect(ordenar('centros de salud')[0]).toBe('ss');
    });

    it('deja a los demás establecimientos antes que la carencia', () => {
        const ids = ordenar('centros de salud');
        expect(ids.indexOf('imss')).toBeLessThan(ids.indexOf('carencia'));
    });

    it('sigue encontrando los Centros de Integración Juvenil', () => {
        expect(ordenar('centros de integracion juvenil')[0]).toBe('cij');
    });
});
