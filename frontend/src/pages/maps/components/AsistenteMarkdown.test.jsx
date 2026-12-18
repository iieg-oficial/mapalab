import { describe, it, expect } from 'vitest';
import { render } from '@testing-library/react';
import AsistenteMarkdown from './AsistenteMarkdown';

describe('AsistenteMarkdown', () => {
    it('renderiza tablas GFM', () => {
        const { container } = render(<AsistenteMarkdown texto={'| A | B |\n|---|---|\n| 1 | 2 |'} />);
        expect(container.querySelector('table')).not.toBeNull();
        expect(container.querySelectorAll('th')).toHaveLength(2);
        expect(container.querySelectorAll('td')).toHaveLength(2);
    });

    it('renderiza listas', () => {
        const { container } = render(<AsistenteMarkdown texto={'- uno\n- dos\n\n1. a\n2. b'} />);
        expect(container.querySelectorAll('ul > li')).toHaveLength(2);
        expect(container.querySelectorAll('ol > li')).toHaveLength(2);
    });

    it('no renderiza HTML crudo', () => {
        const { container } = render(<AsistenteMarkdown texto={'hola <script>x</script> <img src="a" onerror="x()">'} />);
        expect(container.querySelector('script')).toBeNull();
        expect(container.querySelector('img')).toBeNull();
    });
});
