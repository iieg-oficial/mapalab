import { beforeEach, describe, expect, it } from 'vitest';
import { findAllMatches, findNodeMatches, rebuildSearchConfig } from '@services/searchConfig';

const capa = (id, label, extra = {}) => ({ id, label, wmsConfig: { layers: id }, ...extra });

const arbol = [
    {
        id: 'educacion', label: 'Educación', nodeType: 'tema', children: [
            {
                id: 'infra', label: 'Infraestructura', nodeType: 'category', isCategory: true, children: [
                    capa('escuelas', 'Escuelas'),
                    capa('bibliotecas', 'Bibliotecas'),
                    capa('vieja', 'Vieja', { hiddenInMenu: true }),
                ],
            },
            {
                id: 'oculta', label: 'Oculta', nodeType: 'category', hiddenInMenu: true, children: [
                    { id: 'centros', label: 'Centros educativos', nodeType: 'group', forceGroup: true, children: [capa('centros_a', 'Planteles')] },
                ],
            },
            { id: 'vacia', label: 'Vacía', nodeType: 'group', children: [capa('sin_wms', 'Sin WMS', { wmsConfig: undefined })] },
        ],
    },
    {
        id: 'economia', label: 'Economía', nodeType: 'tema', children: [
            {
                id: 'primario', label: 'Sector Primario', nodeType: 'category', children: [
                    { id: 'cultivos', label: 'Clasificador de cultivos', nodeType: 'group', forceGroup: true, children: [capa('maiz', 'Maíz'), capa('agave', 'Agave')] },
                ],
            },
        ],
    },
];

describe('findNodeMatches', () => {
    beforeEach(() => rebuildSearchConfig(arbol));

    it('devuelve categoria con su ruta y sus capas visibles', () => {
        const [nodo] = findNodeMatches('infraestructura');
        expect(nodo).toMatchObject({ id: 'infra', label: 'Infraestructura', nodeType: 'category', path: ['Educación'] });
        expect(nodo.layerIds).toEqual(['escuelas', 'bibliotecas']);
    });

    it('devuelve temas y grupos con todas las hojas de abajo', () => {
        expect(findNodeMatches('economia').map(n => n.id)).toEqual(['economia']);
        expect(findNodeMatches('economia')[0].layerIds).toEqual(['maiz', 'agave']);
        const [grupo] = findNodeMatches('cultivos');
        expect(grupo).toMatchObject({ id: 'cultivos', nodeType: 'group', path: ['Economía', 'Sector Primario'] });
    });

    it('no lista los hijos solo porque su ruta coincide', () => {
        const ids = findNodeMatches('educacion').map(n => n.id);
        expect(ids).toEqual(['educacion']);
    });

    it('omite nodos ocultos y nodos sin capas visibles', () => {
        expect(findNodeMatches('centros educativos')).toEqual([]);
        expect(findNodeMatches('vacia')).toEqual([]);
    });

    it('ordena por palabras cubiertas usando la ruta como apoyo', () => {
        const [primero] = findNodeMatches('cultivos economia');
        expect(primero.id).toBe('cultivos');
        expect(primero.covered).toBe(2);
    });

    it('acepta errores de tipeo y no cambia las capas', () => {
        expect(findNodeMatches('infraestrutura').map(n => n.id)).toEqual(['infra']);
        expect(findAllMatches('infraestructura').map(m => m.layerId)).toEqual(['escuelas', 'bibliotecas']);
    });

    it('sin consulta no devuelve nada', () => {
        expect(findNodeMatches('')).toEqual([]);
        expect(findNodeMatches('   ')).toEqual([]);
    });
});
