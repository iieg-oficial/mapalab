export const DISPOSICION = { esquina: 'esquina', apilado: 'apilado', izquierda: 'izquierda' };
export const SEPARACION = 8;
export const HOLGURA = 24;

export const resolverDisposicion = ({ previo, conversacion, altoChat, altoVentana, abajo, arriba, minPanel }) => {
    const sinPush = { disposicion: DISPOSICION.esquina, altoPanel: null };
    if (!conversacion || !minPanel || !altoChat) return sinPush;
    const libre = altoVentana - abajo - altoChat - SEPARACION - arriba;
    const umbral = previo === DISPOSICION.izquierda ? minPanel + HOLGURA : minPanel;
    if (libre >= umbral) return { disposicion: DISPOSICION.apilado, altoPanel: libre };
    return { disposicion: DISPOSICION.izquierda, altoPanel: null };
};
