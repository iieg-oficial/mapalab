const plataforma = () => (typeof navigator === 'undefined'
    ? ''
    : navigator.userAgentData?.platform || navigator.platform || '');

export const ATAJO_BUSCADOR = /mac/i.test(plataforma()) ? '⌘K' : 'Ctrl+K';

export const esCampoEditable = (el) => !!el && (
    /^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName) || el.isContentEditable
);

export const hayCampoOcupado = (excluir) => {
    const activo = document.activeElement;
    if (activo && activo !== excluir && esCampoEditable(activo)) return true;
    return !!document.querySelector('[aria-modal="true"]');
};
