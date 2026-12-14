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
    beforeEach(() => {
        preguntarAsistente.mockReset();
        localStorage.clear();
    });

    it('restaura la conversación guardada en el navegador', async () => {
        preguntarAsistente.mockImplementationOnce(async (_, { onEvento }) => onEvento({ tipo: 'texto', contenido: 'Hola' }));
        const primero = renderHook(() => useAsistente());
        await act(() => primero.result.current.preguntar('uno'));
        primero.unmount();
        const { result } = renderHook(() => useAsistente());
        expect(result.current.intercambios.map(i => i.texto)).toEqual(['Hola']);
        act(() => result.current.limpiar());
        expect(localStorage.getItem('mapalab:asistente:conversacion')).toBeNull();
    });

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

const responder = (...eventos) => async (_, { onEvento }) => eventos.forEach(onEvento);
const historialEnviado = (n) => preguntarAsistente.mock.calls[n][1].historial;

describe('historial del asistente', () => {
    beforeEach(() => {
        preguntarAsistente.mockReset();
        localStorage.clear();
    });

    it('la segunda pregunta envía el primer intercambio con su contexto', async () => {
        preguntarAsistente.mockImplementationOnce(responder(
            { tipo: 'texto', contenido: ' Hay 3 hospitales ' },
            { tipo: 'contexto', capas: ['hosp', 'esc'], municipio: '14039', year: ['2023', '2024'] },
        ));
        preguntarAsistente.mockImplementationOnce(async () => {});
        const { result } = renderHook(() => useAsistente());
        await act(() => result.current.preguntar('hospitales'));
        expect(historialEnviado(0)).toEqual([]);
        await act(() => result.current.preguntar('y escuelas'));
        expect(historialEnviado(1)).toEqual([
            { role: 'user', content: 'hospitales' },
            { role: 'assistant', content: 'Hay 3 hospitales\n[contexto: capas=hosp,esc; municipio=14039; año=2023,2024]' },
        ]);
    });

    it('omite errores y textos vacíos y manda solo los últimos 3', async () => {
        preguntarAsistente.mockImplementation(async (pregunta, { onEvento }) => {
            if (pregunta === 'falla') onEvento({ tipo: 'error', mensaje: 'x' });
            if (pregunta !== 'vacia') onEvento({ tipo: 'texto', contenido: `r-${pregunta}` });
        });
        const { result } = renderHook(() => useAsistente());
        for (const p of ['p1', 'p2', 'falla', 'p3', 'vacia', 'p4', 'p5']) {
            await act(() => result.current.preguntar(p));
        }
        const enviado = historialEnviado(6);
        expect(enviado.filter(m => m.role === 'user').map(m => m.content)).toEqual(['p2', 'p3', 'p4']);
        expect(enviado.map(m => m.role)).toEqual(['user', 'assistant', 'user', 'assistant', 'user', 'assistant']);
    });

    it('recorta a 600 y conserva la línea de contexto', async () => {
        preguntarAsistente.mockImplementationOnce(responder(
            { tipo: 'texto', contenido: 'a'.repeat(900) },
            { tipo: 'contexto', municipio: '14101' },
        ));
        preguntarAsistente.mockImplementationOnce(async () => {});
        const { result } = renderHook(() => useAsistente());
        await act(() => result.current.preguntar('q'.repeat(700)));
        await act(() => result.current.preguntar('otra'));
        const [usuario, asistente] = historialEnviado(1);
        expect(usuario.content).toHaveLength(600);
        expect(asistente.content).toBe(`${'a'.repeat(600)}\n[contexto: municipio=14101]`);
    });
});

describe('cola del asistente', () => {
    beforeEach(() => {
        preguntarAsistente.mockReset();
        localStorage.clear();
    });

    const esperarEnCola = (eventos) => {
        let soltar;
        const pausa = new Promise(r => { soltar = r; });
        preguntarAsistente.mockImplementationOnce(async (_, { onEvento }) => {
            onEvento({ tipo: 'cola', posicion: 2 });
            onEvento({ tipo: 'cola', posicion: 1 });
            await pausa;
            eventos.forEach(onEvento);
        });
        return () => soltar();
    };

    it.each([
        ['paso', { tipo: 'paso', tool: 'buscar', etiqueta: 'Buscando', estado: 'inicio' }],
        ['texto', { tipo: 'texto', contenido: 'Hola' }],
        ['error', { tipo: 'error', mensaje: 'El asistente está ocupado. Intenta en un momento.' }],
    ])('expone la posición y la quita al llegar %s', async (_caso, evento) => {
        const soltar = esperarEnCola([evento]);
        const { result } = renderHook(() => useAsistente());
        let promesa;
        act(() => { promesa = result.current.preguntar('uno'); });
        await act(async () => {});
        expect(result.current.intercambios[0].cola).toBe(1);
        expect(result.current.ocupado).toBe(true);
        await act(async () => { soltar(); await promesa; });
        expect(result.current.intercambios[0].cola).toBe(0);
    });

    it('limpiar quita la cola en espera', async () => {
        esperarEnCola([]);
        const { result } = renderHook(() => useAsistente());
        act(() => { result.current.preguntar('uno'); });
        await act(async () => {});
        expect(result.current.intercambios[0].cola).toBe(1);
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

describe('historialPara', () => {
    it('ningún mensaje pasa de 800 aunque el contexto traiga muchas capas', async () => {
        const { historialPara } = await import('@pages/maps/hooks/historialAsistente');
        const capas = Array.from({ length: 8 }, (_, n) => `capa_con_un_identificador_bastante_largo_numero_${n}`);
        const [, asistente] = historialPara([{ pregunta: 'uno', texto: 'x'.repeat(600), contexto: { capas, municipio: '14101', year: ['2024'] } }]);
        expect(asistente.content.length).toBeLessThanOrEqual(800);
        expect(asistente.content).toContain('[contexto: capas=');
    });
});
