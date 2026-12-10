const PULGAR = 'M7 10v12M15 5.88 14 10h5.83a2 2 0 0 1 1.92 2.56l-2.33 8A2 2 0 0 1 17.5 22H4a2 2 0 0 1-2-2v-8a2 2 0 0 1 2-2h2.76a2 2 0 0 0 1.79-1.11L12 2a3.13 3.13 0 0 1 3 3.88Z';

const OPCIONES = [
    { valor: 1, etiqueta: 'Respuesta útil', giro: '' },
    { valor: -1, etiqueta: 'Respuesta no útil', giro: 'rotate-180' },
];

const BOTON = 'size-8 flex items-center justify-center rounded-full transition-colors cursor-pointer focus-visible:outline-2 focus-visible:outline-[#703088]';

const AsistenteValoracion = ({ valoracion, onValorar }) => (
    <div className="flex gap-1">
        {OPCIONES.map(({ valor, etiqueta, giro }) => {
            const elegido = valoracion === valor;
            return (
                <button
                    key={valor}
                    type="button"
                    aria-label={etiqueta}
                    aria-pressed={elegido}
                    title={etiqueta}
                    onClick={() => onValorar(valor)}
                    className={`${BOTON} ${elegido ? 'bg-[#F0E6F6] text-[#703088]' : 'bg-white text-[#191919]/50 hover:bg-[#703088]/10 hover:text-[#703088]'}`}
                >
                    <svg
                        aria-hidden="true"
                        viewBox="0 0 24 24"
                        className={`size-4 ${giro}`}
                        fill={elegido ? 'currentColor' : 'none'}
                        fillOpacity={elegido ? 0.25 : undefined}
                        stroke="currentColor"
                        strokeWidth="2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                    >
                        <path d={PULGAR} />
                    </svg>
                </button>
            );
        })}
    </div>
);

export default AsistenteValoracion;
