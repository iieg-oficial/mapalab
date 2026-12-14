import { describe, it, expect, vi, afterEach } from 'vitest';
import { preguntarAsistente } from '@services/asistenteService';

const flujo = (trozos) => new ReadableStream({
    start(c) {
        trozos.forEach(t => c.enqueue(new TextEncoder().encode(t)));
        c.close();
    },
});

describe('preguntarAsistente', () => {
    afterEach(() => vi.unstubAllGlobals());

    it('emite un evento por linea aunque lleguen partidas', async () => {
        vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
            ok: true,
            status: 200,
            body: flujo(['{"tipo":"paso","tool":"a"}\n{"tipo":"te', 'xto","contenido":"hola"}\n{"tipo":"fin"}']),
        }));
        const eventos = [];
        await preguntarAsistente('capas de agua', { onEvento: e => eventos.push(e.tipo) });
        expect(eventos).toEqual(['paso', 'texto', 'fin']);
    });

    it('falla con 503', async () => {
        vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 503, body: null }));
        await expect(preguntarAsistente('capas de agua', { onEvento: () => {} })).rejects.toThrow('no está disponible');
    });
});
