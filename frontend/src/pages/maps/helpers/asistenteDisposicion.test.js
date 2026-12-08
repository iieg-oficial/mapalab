import { describe, it, expect } from 'vitest';
import { resolverDisposicion, DISPOSICION, HOLGURA } from './asistenteDisposicion';

const base = { previo: DISPOSICION.esquina, conversacion: true, altoVentana: 900, abajo: 44, arriba: 108, minPanel: 220 };

describe('resolverDisposicion', () => {
    it('sin conversacion o sin panel abierto deja el chat en la esquina', () => {
        expect(resolverDisposicion({ ...base, conversacion: false, altoChat: 200 }).disposicion).toBe(DISPOSICION.esquina);
        expect(resolverDisposicion({ ...base, minPanel: 0, altoChat: 200 }).disposicion).toBe(DISPOSICION.esquina);
    });

    it('apila y encoge el panel segun lo que ocupa el chat', () => {
        const r = resolverDisposicion({ ...base, altoChat: 200 });
        expect(r.disposicion).toBe(DISPOSICION.apilado);
        expect(r.altoPanel).toBe(900 - 44 - 200 - 8 - 108);
    });

    it('apila justo cuando el panel conserva su minimo', () => {
        const altoChat = 900 - 44 - 8 - 108 - 220;
        expect(resolverDisposicion({ ...base, altoChat }).disposicion).toBe(DISPOSICION.apilado);
        expect(resolverDisposicion({ ...base, altoChat: altoChat + 1 }).disposicion).toBe(DISPOSICION.izquierda);
    });

    it('vuelve a apilar solo con holgura', () => {
        const altoChat = 900 - 44 - 8 - 108 - 220;
        const previo = DISPOSICION.izquierda;
        expect(resolverDisposicion({ ...base, previo, altoChat }).disposicion).toBe(DISPOSICION.izquierda);
        expect(resolverDisposicion({ ...base, previo, altoChat: altoChat - HOLGURA }).disposicion).toBe(DISPOSICION.apilado);
    });
});
