import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('@services/layerMetadataService', () => ({
    getLayerPeriodicity: vi.fn(async () => ({})),
    dateColumnOf: vi.fn(() => 'fecha_periodo_seleccion'),
}));

import { conColumnaVigente, restaurarFechas } from '@pages/maps/helpers/fechaCompartida';

describe('conColumnaVigente', () => {
    it('cambia la columna legada por la vigente', () => {
        expect(conColumnaVigente("fecha >= '2026-01-01' AND fecha < '2027-01-01'", 'fecha_periodo_seleccion'))
            .toBe("fecha_periodo_seleccion >= '2026-01-01' AND fecha_periodo_seleccion < '2027-01-01'");
    });

    it('no toca un filtro que ya usa la columna vigente', () => {
        const cql = "fecha_periodo_seleccion >= '2026-01-01'";
        expect(conColumnaVigente(cql, 'fecha_periodo_seleccion')).toBe(cql);
    });

    it('deja el filtro si la capa sigue en fecha', () => {
        expect(conColumnaVigente("fecha >= '2026-01-01'", 'fecha')).toBe("fecha >= '2026-01-01'");
    });
});

describe('restaurarFechas', () => {
    let applyFilter;
    let applyDefaultDate;

    beforeEach(() => {
        applyFilter = vi.fn();
        applyDefaultDate = vi.fn();
    });

    it('aplica la fecha por defecto a la capa compartida sin fecha', () => {
        restaurarFechas({ fechas: [['violacion', null]], applyFilter, applyDefaultDate });
        expect(applyDefaultDate).toHaveBeenCalledWith('violacion');
        expect(applyFilter).not.toHaveBeenCalled();
    });

    it('reescribe la fecha guardada con la columna vigente', async () => {
        restaurarFechas({ fechas: [['poblacion', "fecha >= '2026-01-01'"]], applyFilter, applyDefaultDate });
        await vi.waitFor(() => expect(applyFilter).toHaveBeenCalled());
        expect(applyFilter).toHaveBeenCalledWith('poblacion', 'date', "fecha_periodo_seleccion >= '2026-01-01'");
        expect(applyDefaultDate).not.toHaveBeenCalled();
    });
});
