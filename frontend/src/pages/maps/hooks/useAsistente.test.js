import { act, renderHook } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

const servicio = vi.hoisted(() => ({ preguntarAsistente: vi.fn(), valorarRespuesta: vi.fn() }));

vi.mock('@services/asistenteService', () => servicio);
vi.mock('@services/shareService', () => ({ fetchShare: vi.fn() }));
vi.mock('@pages/maps/hooks/useShareDeserializer', () => ({ useShareDeserializer: () => vi.fn() }));
vi.mock('@pages/maps/hooks/useShareSerializer', () => ({ useShareSerializer: () => vi.fn() }));

const { useAsistente } = await import('./useAsistente');

const ID = '0123456789abcdef';

const conRespuesta = async () => {
    servicio.preguntarAsistente.mockImplementation(async (_pregunta, { onEvento }) => {
        onEvento({ tipo: 'consulta', id: ID });
        onEvento({ tipo: 'texto', contenido: 'Hola' });
    });
    const hook = renderHook(() => useAsistente());
    await act(() => hook.result.current.preguntar('¿Cuántos?'));
    return hook;
};

describe('useAsistente valoración', () => {
    beforeEach(() => {
        localStorage.clear();
        vi.clearAllMocks();
    });

    it('guarda idConsulta del evento consulta', async () => {
        const { result } = await conRespuesta();
        expect(result.current.intercambios[0]).toMatchObject({ idConsulta: ID, valoracion: 0, texto: 'Hola' });
    });

    it('valora de forma optimista y no repite el mismo valor', async () => {
        servicio.valorarRespuesta.mockResolvedValue();
        const { result } = await conRespuesta();
        const id = result.current.intercambios[0].id;
        await act(() => result.current.valorar(id, 1));
        expect(result.current.intercambios[0].valoracion).toBe(1);
        expect(servicio.valorarRespuesta).toHaveBeenCalledWith(ID, 1);
        await act(() => result.current.valorar(id, 1));
        expect(servicio.valorarRespuesta).toHaveBeenCalledTimes(1);
        await act(() => result.current.valorar(id, -1));
        expect(result.current.intercambios[0].valoracion).toBe(-1);
        expect(servicio.valorarRespuesta).toHaveBeenLastCalledWith(ID, -1);
    });

    it('revierte si el servicio falla', async () => {
        let rechazar;
        servicio.valorarRespuesta.mockImplementation(() => new Promise((_, r) => { rechazar = r; }));
        const { result } = await conRespuesta();
        const id = result.current.intercambios[0].id;
        let pendiente;
        act(() => { pendiente = result.current.valorar(id, -1); });
        expect(result.current.intercambios[0].valoracion).toBe(-1);
        await act(async () => {
            rechazar(new Error('falla'));
            await pendiente;
        });
        expect(result.current.intercambios[0].valoracion).toBe(0);
    });
});
