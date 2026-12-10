import { beforeEach, describe, expect, it } from 'vitest';
import {
    LLAVE_CONVERSACION,
    MAXIMO_INTERCAMBIOS,
    borrarConversacion,
    guardarConversacion,
    leerConversacion,
} from './conversacionAsistente';

const intercambio = (id, cambios = {}) => ({
    id,
    pregunta: `Pregunta ${id}`,
    pasos: [{ tool: 'buscar', etiqueta: 'Buscando capas', estado: 'fin' }],
    texto: 'Respuesta',
    url: '',
    fuentes: [],
    error: '',
    activo: false,
    aplicado: true,
    ...cambios,
});

describe('conversacionAsistente', () => {
    beforeEach(() => localStorage.clear());

    it('guarda solo los intercambios terminados y sin estado de deshacer', () => {
        guardarConversacion([intercambio(1), intercambio(2, { activo: true })]);
        const leida = leerConversacion();
        expect(leida).toHaveLength(1);
        expect(leida[0]).toMatchObject({ id: 1, activo: false, aplicado: false });
    });

    it('limita la cantidad de intercambios', () => {
        const lista = Array.from({ length: MAXIMO_INTERCAMBIOS + 5 }, (_, i) => intercambio(i + 1));
        guardarConversacion(lista);
        const leida = leerConversacion();
        expect(leida).toHaveLength(MAXIMO_INTERCAMBIOS);
        expect(leida[0].id).toBe(6);
    });

    it('ignora JSON roto y entradas inválidas', () => {
        localStorage.setItem(LLAVE_CONVERSACION, '{roto');
        expect(leerConversacion()).toEqual([]);
        localStorage.setItem(LLAVE_CONVERSACION, JSON.stringify([null, { id: 'x' }, intercambio(3)]));
        expect(leerConversacion().map(i => i.id)).toEqual([3]);
    });

    it('marca como error los pasos que quedaron a medias', () => {
        guardarConversacion([intercambio(1, { pasos: [{ tool: 'a', etiqueta: 'A', estado: 'inicio' }] })]);
        expect(leerConversacion()[0].pasos[0].estado).toBe('error');
    });

    it('borra la conversación', () => {
        guardarConversacion([intercambio(1)]);
        borrarConversacion();
        expect(localStorage.getItem(LLAVE_CONVERSACION)).toBeNull();
    });

    it('conserva el contexto limpio y descarta el inválido', () => {
        guardarConversacion([
            intercambio(1, { contexto: { capas: ['a', 2, 'b'], municipio: '14101', year: ['2024', null] } }),
            intercambio(2, { contexto: 'roto' }),
            intercambio(3, { contexto: { capas: [1], municipio: 5 } }),
            intercambio(4),
        ]);
        expect(leerConversacion().map(i => i.contexto)).toEqual([
            { capas: ['a', 'b'], municipio: '14101', year: ['2024'] },
            null,
            null,
            null,
        ]);
    });

    it('conserva idConsulta y valoracion válidos y limpia los inválidos', () => {
        guardarConversacion([
            intercambio(1, { idConsulta: '0123456789abcdef', valoracion: 1 }),
            intercambio(2, { idConsulta: '0123456789ABCDEF', valoracion: -1 }),
            intercambio(3, { idConsulta: '<script>', valoracion: 5 }),
            intercambio(4, { idConsulta: 42, valoracion: '1' }),
            intercambio(5),
        ]);
        expect(leerConversacion().map(({ idConsulta, valoracion }) => ({ idConsulta, valoracion }))).toEqual([
            { idConsulta: '0123456789abcdef', valoracion: 1 },
            { idConsulta: '', valoracion: -1 },
            { idConsulta: '', valoracion: 0 },
            { idConsulta: '', valoracion: 0 },
            { idConsulta: '', valoracion: 0 },
        ]);
    });
});
