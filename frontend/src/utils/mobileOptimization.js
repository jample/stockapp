/**
 * Mobile optimization utilities
 */

// Detect if device is mobile
export const isMobileDevice = () => {
  return window.innerWidth <= 768 || /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent);
};

// Detect if device supports touch
export const isTouchDevice = () => {
  return 'ontouchstart' in window || navigator.maxTouchPoints > 0 || navigator.msMaxTouchPoints > 0;
};

// Get optimal chart configuration for mobile
export const getMobileChartConfig = () => {
  const isMobile = isMobileDevice();
  
  return {
    responsive: true,
    maintainAspectRatio: false,
    devicePixelRatio: window.devicePixelRatio || 1,
    animation: {
      duration: isMobile ? 300 : 1000, // Faster animations on mobile
    },
    elements: {
      point: {
        radius: isMobile ? 2 : 3,
        hoverRadius: isMobile ? 4 : 6,
      },
      line: {
        borderWidth: isMobile ? 1.5 : 2,
      },
    },
    plugins: {
      legend: {
        position: isMobile ? 'bottom' : 'top',
        labels: {
          boxWidth: isMobile ? 12 : 20,
          padding: isMobile ? 10 : 20,
          font: {
            size: isMobile ? 10 : 12,
          },
        },
      },
      tooltip: {
        titleFont: {
          size: isMobile ? 12 : 14,
        },
        bodyFont: {
          size: isMobile ? 11 : 13,
        },
        padding: isMobile ? 8 : 12,
      },
    },
    scales: {
      x: {
        ticks: {
          font: {
            size: isMobile ? 10 : 12,
          },
          maxTicksLimit: isMobile ? 6 : 10,
        },
      },
      y: {
        ticks: {
          font: {
            size: isMobile ? 10 : 12,
          },
        },
      },
    },
  };
};

// Optimize chart data for mobile performance
export const optimizeChartDataForMobile = (data, maxPoints = 100) => {
  if (!isMobileDevice() || !data || data.length <= maxPoints) {
    return data;
  }
  
  // Reduce data points for better mobile performance
  const step = Math.ceil(data.length / maxPoints);
  return data.filter((_, index) => index % step === 0);
};

// Add touch event handlers for better mobile interaction
export const addTouchSupport = (element, handlers) => {
  if (!isTouchDevice() || !element) return;
  
  let touchStartX = 0;
  let touchStartY = 0;
  
  element.addEventListener('touchstart', (e) => {
    touchStartX = e.touches[0].clientX;
    touchStartY = e.touches[0].clientY;
    if (handlers.onTouchStart) handlers.onTouchStart(e);
  }, { passive: true });
  
  element.addEventListener('touchmove', (e) => {
    if (handlers.onTouchMove) handlers.onTouchMove(e);
  }, { passive: true });
  
  element.addEventListener('touchend', (e) => {
    const touchEndX = e.changedTouches[0].clientX;
    const touchEndY = e.changedTouches[0].clientY;
    
    const deltaX = touchEndX - touchStartX;
    const deltaY = touchEndY - touchStartY;
    
    // Detect swipe gestures
    if (Math.abs(deltaX) > Math.abs(deltaY)) {
      if (Math.abs(deltaX) > 50) {
        if (deltaX > 0 && handlers.onSwipeRight) {
          handlers.onSwipeRight(e);
        } else if (deltaX < 0 && handlers.onSwipeLeft) {
          handlers.onSwipeLeft(e);
        }
      }
    } else {
      if (Math.abs(deltaY) > 50) {
        if (deltaY > 0 && handlers.onSwipeDown) {
          handlers.onSwipeDown(e);
        } else if (deltaY < 0 && handlers.onSwipeUp) {
          handlers.onSwipeUp(e);
        }
      }
    }
    
    if (handlers.onTouchEnd) handlers.onTouchEnd(e);
  }, { passive: true });
};

// Prevent zoom on double tap for better UX
export const preventDoubleTabZoom = (element) => {
  if (!element || !isTouchDevice()) return;
  
  let lastTouchEnd = 0;
  element.addEventListener('touchend', (e) => {
    const now = new Date().getTime();
    if (now - lastTouchEnd <= 300) {
      e.preventDefault();
    }
    lastTouchEnd = now;
  }, false);
};

// Optimize scroll performance
export const optimizeScrollPerformance = (element) => {
  if (!element) return;
  
  element.style.webkitOverflowScrolling = 'touch';
  element.style.overflowScrolling = 'touch';
};

// Get viewport dimensions
export const getViewportDimensions = () => {
  return {
    width: Math.max(document.documentElement.clientWidth || 0, window.innerWidth || 0),
    height: Math.max(document.documentElement.clientHeight || 0, window.innerHeight || 0),
  };
};

// Check if device is in landscape mode
export const isLandscape = () => {
  const { width, height } = getViewportDimensions();
  return width > height;
};

// Get safe area insets for devices with notches
export const getSafeAreaInsets = () => {
  const style = getComputedStyle(document.documentElement);
  return {
    top: parseInt(style.getPropertyValue('--sat') || style.getPropertyValue('env(safe-area-inset-top)') || '0'),
    right: parseInt(style.getPropertyValue('--sar') || style.getPropertyValue('env(safe-area-inset-right)') || '0'),
    bottom: parseInt(style.getPropertyValue('--sab') || style.getPropertyValue('env(safe-area-inset-bottom)') || '0'),
    left: parseInt(style.getPropertyValue('--sal') || style.getPropertyValue('env(safe-area-inset-left)') || '0'),
  };
};

// Debounce function for resize events
export const debounce = (func, wait) => {
  let timeout;
  return function executedFunction(...args) {
    const later = () => {
      clearTimeout(timeout);
      func(...args);
    };
    clearTimeout(timeout);
    timeout = setTimeout(later, wait);
  };
};