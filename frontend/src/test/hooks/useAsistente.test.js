import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useAsistente, lineaFuente } from '@pages/maps/hooks/useAsistente';
import { preguntarAsistente } from '@services/asistenteService';

vi.mock('@services/asistenteService', () => ({ preguntarAsistente: vi.fn() }));
vi.mock('@services/shareService', () => ({ fetchShare: vi.fn() }));
vi.mock('@pages/maps/hooks/useShareDeserializer', () => ({ useShareDeserializer: () => vi.fn() }));
vi.mock('@pages/maps/hooks/useShareSerializer', () => ({ useShareSerializer: () => vi.fn() }));

const fuente = { tipo: 'fuente', capa: 'Hospitales', id: 'hospitales_imss', conteo: 2, municipio: 'Guadalajara', year: '2024' };

describe('useAsistente', () => {
    beforeEach(() => preguntarAsistente.mockReset());

    it('guarda cada pregunta como un intercambio con sus fuentes', async () => {
        preguntarAsistente.mockImplementationOnce(async (_, { onEvento }) => {
            onEvento(fuente);
            onEvento({ ...fuente, id: 'otra', conteo: 1234 });
        });
        const { result } = renderHook(() => useAsistente());
        await act(() => result.current.preguntar('hospitales en guadalajara'));
        expect(result.current.intercambios).toHaveLength(1);
        expect(result.current.intercambios[0].pregunta).toBe('hospitales en guadalajara');
        expect(result.current.intercambios[0].fuentes.map(f => f.id)).toEqual(['hospitales_imss', 'otra']);
        expect(result.current.intercambios[0].activo).toBe(false);
    });

    it('conserva el historial y separa las fuentes de cada pregunta', async () => {
        preguntarAsistente.mockImplementationOnce(async (_, { onEvento }) => onEvento(fuente));
        preguntarAsistente.mockImplementationOnce(async (_, { onEvento }) => onEvento({ tipo: 'texto', contenido: 'Hola' }));
        const { result } = renderHook(() => useAsistente());
        await act(() => result.current.preguntar('uno'));
        await act(() => result.current.preguntar('dos'));
        const [primero, segundo] = result.current.intercambios;
        expect(primero.fuentes).toHaveLength(1);
        expect(segundo.fuentes).toEqual([]);
        expect(segundo.texto).toBe('Hola');
        expect(result.current.ocupado).toBe(false);
    });

    it('limpiar vacía la conversación', async () => {
        preguntarAsistente.mockImplementationOnce(async () => {});
        const { result } = renderHook(() => useAsistente());
        await act(() => result.current.preguntar('uno'));
        act(() => result.current.limpiar());
        expect(result.current.intercambios).toEqual([]);
    });
});

describe('lineaFuente', () => {
    it('formatea y omite partes ausentes', () => {
        expect(lineaFuente(fuente)).toBe('Fuente: Hospitales · Guadalajara · 2024 → 2');
        expect(lineaFuente({ capa: 'Escuelas', conteo: 12345 })).toBe('Fuente: Escuelas → 12,345');
    });
});
