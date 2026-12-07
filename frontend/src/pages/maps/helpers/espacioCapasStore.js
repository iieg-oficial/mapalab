let estado = { minAlto: 0, arriba: 0, derecha: 0 };
const oyentes = new Set();

export const espacioCapasStore = {
    subscribe(oyente) {
        oyentes.add(oyente);
        return () => oyentes.delete(oyente);
    },
    get() {
        return estado;
    },
    fijar(parcial) {
        const siguiente = { ...estado, ...parcial };
        if (Object.keys(siguiente).every(k => siguiente[k] === estado[k])) return;
        estado = siguiente;
        oyentes.forEach(oyente => oyente());
    },
};
