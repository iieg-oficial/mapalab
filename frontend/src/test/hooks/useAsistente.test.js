import { describe, it, expect, vi, beforeEach } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useAsistente, lineaFuente } from '@pages/maps/hooks/useAsistente';
import { preguntarAsistente } from '@services/asistenteService';

vi.mock('@services/asistenteService', () => ({ preguntarAsistente: vi.fn() }));
vi.mock('@services/shareService', () => ({ fetchShare: vi.fn() }));
vi.mock('@pages/maps/hooks/useShareDeserializer', () => ({ useShareDeserializer: () => vi.fn() }));
vi.mock('@pages/maps/hooks/useShareSerializer', () => ({ useShareSerializer: () => vi.fn() }));

const fuente = { tipo: 'fuente', capa: 'Hospitales', id: 'hospitales_imss', conteo: 2, municipio: 'Guadalajara', year: '2024' };

describe('useAsistente fuentes', () => {
    beforeEach(() => preguntarAsistente.mockReset());

    it('junta las fuentes y las reinicia en cada pregunta', async () => {
        preguntarAsistente.mockImplementationOnce(async (_, { onEvento }) => {
            onEvento(fuente);
            onEvento({ ...fuente, id: 'otra', conteo: 1234 });
        });
        const { result } = renderHook(() => useAsistente());
        await act(() => result.current.preguntar('hospitales en guadalajara'));
        expect(result.current.fuentes.map(f => f.id)).toEqual(['hospitales_imss', 'otra']);
        preguntarAsistente.mockImplementationOnce(async () => {});
        await act(() => result.current.preguntar('otra pregunta'));
        expect(result.current.fuentes).toEqual([]);
    });
});

describe('lineaFuente', () => {
    it('formatea y omite partes ausentes', () => {
        expect(lineaFuente(fuente)).toBe('Fuente: Hospitales · Guadalajara · 2024 → 2');
        expect(lineaFuente({ capa: 'Escuelas', conteo: 12345 })).toBe('Fuente: Escuelas → 12,345');
    });
});
