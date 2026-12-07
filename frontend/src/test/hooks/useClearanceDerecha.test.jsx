import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render } from '@testing-library/react';
import { useRef } from 'react';
import { BiomboProvider, useClearance, useObstacle } from 'biombo/react';

const caja = (x, y, width, height) => ({ x, y, width, height, left: x, top: y, right: x + width, bottom: y + height });

const Escena = ({ obstaculo, objetivo }) => {
    const obstaculoRef = useRef(null);
    const objetivoRef = useRef(null);
    useObstacle(obstaculoRef);
    const derecha = useClearance(objetivoRef, { side: 'right', base: 8, gap: 12 });
    return (
        <>
            <div ref={(n) => { obstaculoRef.current = n; if (n) n.getBoundingClientRect = () => obstaculo; }} />
            <div data-testid="objetivo" data-derecha={derecha} ref={(n) => { objetivoRef.current = n; if (n) n.getBoundingClientRect = () => objetivo ?? caja(0, 0, 0, 0); }} />
        </>
    );
};

const montar = (obstaculo, objetivo) => render(
    <BiomboProvider listenEscape={false} cycleKey={false}>
        <Escena obstaculo={obstaculo} objetivo={objetivo} />
    </BiomboProvider>,
);

describe('useClearance a la derecha', () => {
    beforeEach(() => {
        vi.stubGlobal('ResizeObserver', class { observe() {} disconnect() {} });
        window.innerWidth = 1200;
        window.innerHeight = 800;
    });

    it('se desplaza a la izquierda del panel cuando lo cubre', () => {
        const { getByTestId } = montar(caja(811, 108, 373, 600), caja(1000, 700, 44, 44));
        expect(Number(getByTestId('objetivo').dataset.derecha)).toBe(16 + 373 + 12);
    });

    it('se queda en su base cuando el panel no lo cubre', () => {
        const { getByTestId } = montar(caja(811, 108, 373, 400), caja(1000, 700, 44, 44));
        expect(Number(getByTestId('objetivo').dataset.derecha)).toBe(8);
    });
});
