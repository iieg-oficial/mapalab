import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import PieNumeralia from '@mapsComponents/LayerDetailModal/components/PieNumeralia';

describe('PieNumeralia', () => {
    it('pinta el texto del pie', () => {
        render(<PieNumeralia texto="* Cifras preliminares" />);
        expect(screen.getByText('* Cifras preliminares')).toBeInTheDocument();
    });

    it('no pinta nada si viene vacío', () => {
        const { container } = render(<PieNumeralia texto="   " compacto />);
        expect(container).toBeEmptyDOMElement();
    });

    it('no pinta nada si no hay texto', () => {
        const { container } = render(<PieNumeralia />);
        expect(container).toBeEmptyDOMElement();
    });
});
