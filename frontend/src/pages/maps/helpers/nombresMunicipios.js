const MAXIMO = 15;

export const textoNombres = (nombres = [], maximo = MAXIMO) => {
    const ordenados = [...nombres].sort((a, b) => a.localeCompare(b, 'es', { sensitivity: 'base' }));
    if (ordenados.length <= maximo) return ordenados.join(', ');
    const resto = ordenados.length - maximo;
    return `${ordenados.slice(0, maximo).join(', ')} y ${resto} más`;
};
