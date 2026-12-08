import { useEffect, useMemo, useRef, useState } from 'react';
import Tooltip from '@components/Tooltip';
import Badge from '@components/Badge';
import { useView3d } from '@contexts/View3dContext';
import { useDron } from '@contexts/DronContext';
import { useMapsContext } from '@hooks/useMaps';
import { useRotacionClicDerecho } from '@hooksMaps/useRotacionClicDerecho';
import icoNorte from '@icons/ico_n.svg';
import { trackNorthReset } from '@services/analyticsService';

const BotonNorte = ({ getActiveMap, ancho = false, oculto = false }) => {
    const view3d = useView3d();
    const dron = useDron();
    const imagenRef = useRef(null);
    const [rotacion, setRotacion] = useState(0);
    const { areMeasurementToolsVisible, areAnnotationToolsVisible, isDrawing, compareMode, paneMapInstances } = useMapsContext();
    const map = getActiveMap();
    const mapas = useMemo(
        () => (compareMode?.active ? [paneMapInstances?.[0], paneMapInstances?.[1]] : [map]),
        [compareMode?.active, paneMapInstances, map],
    );
    useRotacionClicDerecho(mapas, !view3d.active && !areMeasurementToolsVisible && !areAnnotationToolsVisible && !isDrawing);

    useEffect(() => {
        const view = map?.getView();
        if (!view) return undefined;
        const alCambiar = () => setRotacion(view.getRotation() || 0);
        alCambiar();
        view.on('change:rotation', alCambiar);
        return () => view.un('change:rotation', alCambiar);
    }, [map]);

    const { activo: enDron, suscribir } = dron;
    useEffect(() => {
        if (!enDron) return undefined;
        return suscribir((t) => {
            if (t && imagenRef.current) imagenRef.current.style.transform = `rotate(${-t.dron.rumbo}deg)`;
        });
    }, [enDron, suscribir]);

    const grados = view3d.active ? -view3d.bearing : (rotacion * 180) / Math.PI;
    const orientar = () => {
        if (enDron) {
            dron.accionesRef.current.norte?.();
            return;
        }
        trackNorthReset(view3d.active ? '3d' : '2d');
        if (view3d.active) {
            view3d.setBearing(0);
            return;
        }
        map?.getView().animate({ rotation: 0, duration: 250 });
    };

    return (
        <Tooltip content="Orientar al norte · clic derecho y arrastrar para girar">
            <button type="button" onClick={orientar} className={`relative ${ancho ? 'w-24' : 'w-11'} ${oculto ? 'hidden' : 'flex'} justify-center p-1 cursor-pointer transition-[width] duration-300`} aria-label="Orientar al norte">
                <img ref={imagenRef} src={icoNorte} alt="" className={`${ancho ? 'h-16' : 'h-12'} w-auto transition-transform duration-200`} style={enDron ? undefined : { transform: `rotate(${grados}deg)` }} />
                <Badge variant="pill" color="orange" text="BETA" className="absolute -top-2 right-0 text-[8px] px-1.5 pointer-events-none" />
            </button>
        </Tooltip>
    );
};

export default BotonNorte;
