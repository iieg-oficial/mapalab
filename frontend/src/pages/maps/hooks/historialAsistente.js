export const MAXIMO_PARES = 3;
export const MAXIMO_CONTENIDO = 600;
export const MAXIMO_TOTAL = 4000;
export const MAXIMO_MENSAJE = 800;

const recortar = (valor) => (typeof valor === 'string' ? valor.trim().slice(0, MAXIMO_CONTENIDO) : '');

export const lineaContexto = (contexto) => {
    if (!contexto) return '';
    const partes = [];
    if (contexto.capas?.length) partes.push(`capas=${contexto.capas.join(',')}`);
    if (contexto.municipio) partes.push(`municipio=${contexto.municipio}`);
    if (contexto.year?.length) partes.push(`año=${contexto.year.join(',')}`);
    return partes.length ? `\n[contexto: ${partes.join('; ')}]` : '';
};

const parDe = (i) => {
    const pregunta = recortar(i.pregunta);
    const linea = lineaContexto(i.contexto).slice(0, MAXIMO_MENSAJE - 1);
    const texto = recortar(i.texto).slice(0, MAXIMO_MENSAJE - linea.length);
    if (!pregunta || !texto) return null;
    return [
        { role: 'user', content: pregunta },
        { role: 'assistant', content: texto + linea },
    ];
};

const largo = (pares) => pares.flat().reduce((total, m) => total + m.content.length, 0);

export const historialPara = (intercambios) => {
    const pares = intercambios
        .filter(i => !i.activo && !i.error)
        .map(parDe)
        .filter(Boolean)
        .slice(-MAXIMO_PARES);
    while (pares.length && largo(pares) > MAXIMO_TOTAL) pares.shift();
    return pares.flat();
};
