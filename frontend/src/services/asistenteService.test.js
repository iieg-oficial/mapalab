import { afterEach, describe, expect, it, vi } from 'vitest';
import { valorarRespuesta } from './asistenteService';

describe('valorarRespuesta', () => {
    afterEach(() => vi.unstubAllGlobals());

    it('envía id_consulta y valor', async () => {
        const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 204 });
        vi.stubGlobal('fetch', fetchMock);
        await valorarRespuesta('0123456789abcdef', -1);
        const [url, opciones] = fetchMock.mock.calls[0];
        expect(url).toMatch(/asistente\/valoracion$/);
        expect(opciones.method).toBe('POST');
        expect(JSON.parse(opciones.body)).toEqual({ id_consulta: '0123456789abcdef', valor: -1 });
    });

    it('lanza si la respuesta no es correcta', async () => {
        vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 422 }));
        await expect(valorarRespuesta('x', 1)).rejects.toThrow();
    });
});
