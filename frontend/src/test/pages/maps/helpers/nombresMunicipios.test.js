import { describe, expect, it } from 'vitest';
import { textoNombres } from '@pages/maps/helpers/nombresMunicipios';

describe('textoNombres', () => {
    it('ordena y une los nombres', () => {
        expect(textoNombres(['Zapopan', 'Acatlán de Juárez', 'Guadalajara'])).toBe('Acatlán de Juárez, Guadalajara, Zapopan');
    });

    it('resume lo que pasa del máximo', () => {
        expect(textoNombres(['C', 'A', 'B', 'D'], 2)).toBe('A, B y 2 más');
    });
});
