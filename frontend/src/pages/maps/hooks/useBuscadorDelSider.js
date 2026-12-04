import { useState, useRef, useCallback, useEffect } from 'react';

const useBuscadorDelSider = ({
    treatAsMobile,
    isOpen,
    toggleSider,
    setIsHovered,
    openMenusCount,
    siderRef,
    handleMouseLeave,
    shouldAutoOpenSearch,
    clearAutoOpen
}) => {
    const [focusRequest, setFocusRequest] = useState(0);
    const focusedRef = useRef(false);
    const autoOpenProcessedRef = useRef(false);

    const requestSearchFocus = useCallback(() => {
        if (treatAsMobile) {
            if (!isOpen) toggleSider();
        } else {
            setIsHovered(true);
        }
        setFocusRequest((n) => n + 1);
    }, [treatAsMobile, isOpen, toggleSider, setIsHovered]);

    useEffect(() => {
        if (shouldAutoOpenSearch && !autoOpenProcessedRef.current) {
            autoOpenProcessedRef.current = true;
            clearAutoOpen();
            requestSearchFocus();
        }
    }, [shouldAutoOpenSearch, clearAutoOpen, requestSearchFocus]);

    const handleSearchFocusChange = useCallback((focused) => {
        focusedRef.current = focused;
        if (!focused && !treatAsMobile && openMenusCount === 0 && !siderRef.current?.matches(':hover')) handleMouseLeave();
    }, [treatAsMobile, openMenusCount, siderRef, handleMouseLeave]);

    const handleSiderMouseLeave = useCallback(() => {
        if (!focusedRef.current) handleMouseLeave();
    }, [handleMouseLeave]);

    return { focusRequest, requestSearchFocus, handleSearchFocusChange, handleSiderMouseLeave };
};

export default useBuscadorDelSider;
