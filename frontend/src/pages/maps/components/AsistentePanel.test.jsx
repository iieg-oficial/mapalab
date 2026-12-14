import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import AsistentePanel from './AsistentePanel';

const base = {
    pregunta: '¿Cuántos?',
    pasos: [],
    texto: 'Respuesta',
    url: '',
    fuentes: [],
    error: '',
    activo: false,
    aplicado: false,
    ultimo: true,
    idConsulta: '0123456789abcdef',
    valoracion: 0,
};

const botones = () => screen.queryAllByRole('button', { name: /Respuesta (no )?útil/ });

describe('AsistentePanel valoración', () => {
    it('muestra los botones y llama a onValorar', () => {
        const onValorar = vi.fn();
        render(<AsistentePanel {...base} valoracion={1} onValorar={onValorar} />);
        const util = screen.getByRole('button', { name: 'Respuesta útil' });
        const noUtil = screen.getByRole('button', { name: 'Respuesta no útil' });
        expect(util.getAttribute('aria-pressed')).toBe('true');
        expect(noUtil.getAttribute('aria-pressed')).toBe('false');
        fireEvent.click(noUtil);
        expect(onValorar).toHaveBeenCalledWith(-1);
    });

    it.each([
        ['activo', { activo: true }],
        ['sin idConsulta', { idConsulta: '' }],
        ['sin texto', { texto: '' }],
        ['con error', { error: 'falló' }],
    ])('no muestra los botones %s', (_caso, cambios) => {
        render(<AsistentePanel {...base} {...cambios} onValorar={vi.fn()} />);
        expect(botones()).toHaveLength(0);
    });
});

describe('AsistentePanel cola', () => {
    it.each([
        [1, 'En fila: 1 persona antes'],
        [3, 'En fila: 3 personas antes'],
    ])('muestra la posición %i mientras espera', (cola, texto) => {
        render(<AsistentePanel {...base} texto="" activo={true} cola={cola} />);
        expect(screen.getByText(texto)).toBeTruthy();
        expect(screen.queryByText('Pensando…')).toBeNull();
    });

    it('no la muestra sin cola o terminado', () => {
        render(<AsistentePanel {...base} texto="" activo={false} cola={2} />);
        expect(screen.queryByText(/En fila/)).toBeNull();
    });
});
