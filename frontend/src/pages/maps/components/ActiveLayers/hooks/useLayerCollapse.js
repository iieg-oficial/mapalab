import { useState, useEffect, useRef } from 'react';
import { MOBILE_BREAKPOINT } from '@constants/sider';
import { useZenMode } from '../../ZenMode';
import { useAlMinimizarInterfaz } from '@contexts/AsistenteContext';

export const useLayerCollapse = (unifiedLayers) => {
    const [isCollapsed, setIsCollapsed] = useState(() => window.innerWidth < MOBILE_BREAKPOINT);
    const [isManuallyCollapsed, setIsManuallyCollapsed] = useState(() => window.innerWidth < MOBILE_BREAKPOINT);
    const { isZenMode } = useZenMode();
    const zenRef = useRef(false);

    useEffect(() => {
        const entraZen = isZenMode && !zenRef.current;
        zenRef.current = isZenMode;
        if (entraZen) {
            setIsCollapsed(true);
            setIsManuallyCollapsed(true);
        } else if (isCollapsed && unifiedLayers.length > 0 && !isManuallyCollapsed) {
            setIsCollapsed(false);
        }
    }, [unifiedLayers.length, isCollapsed, isManuallyCollapsed, isZenMode]);

    const handleManualCollapse = () => {
        setIsCollapsed(true);
        setIsManuallyCollapsed(true);
    };

    useAlMinimizarInterfaz(handleManualCollapse);

    const handleExpand = () => {
        setIsCollapsed(false);
        setIsManuallyCollapsed(false);
    };

    return {
        isCollapsed,
        isManuallyCollapsed,
        handleManualCollapse,
        handleExpand,
    };
};
