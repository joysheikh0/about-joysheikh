
(() => {
  "use strict";

  // Avoid duplicate initialization
  if (window.__bottomGestureInitialized) return;
  window.__bottomGestureInitialized = true;

  const JUMP_ZONE = 120;
  const DOUBLE_TAP_DELAY = 350;
  const MOVE_THRESHOLD = 8;
  const MAX_SPEED = 35;
  const SPEED_FACTOR = 0.8;

  let lastTapTime = 0;
  let lastTapTarget = null;
  let activePointer = null;
  let previousY = 0;
  let velocity = 0;
  let animationFrame = null;

  const isInteractive = (element) => {
    if (!element || !(element instanceof Element)) return true;

    return !!element.closest(
      "a, button, input, textarea, select, " +
      "[contenteditable], video, audio, iframe, canvas, " +
      "img, svg, [role='button'], [role='link']"
    );
  };

  const isBlankArea = (element) => {
    if (!element || !(element instanceof Element)) return false;
    if (isInteractive(element)) return false;

    // Only activate on elements without text content
    return element.textContent.trim() === "";
  };

  const getZone = (y) => {
    if (y <= JUMP_ZONE) return "top";
    if (y >= window.innerHeight - JUMP_ZONE) return "bottom";
    return null;
  };

  const stopScroll = () => {
    velocity = 0;

    if (animationFrame !== null) {
      cancelAnimationFrame(animationFrame);
      animationFrame = null;
    }
  };

  const runScroll = () => {
    if (!velocity) {
      animationFrame = null;
      return;
    }

    window.scrollBy(0, velocity);
    animationFrame = requestAnimationFrame(runScroll);
  };

  const startScroll = () => {
    if (animationFrame === null && velocity !== 0) {
      animationFrame = requestAnimationFrame(runScroll);
    }
  };

  const jumpTo = (destination) => {
    stopScroll();

    window.scrollTo({
      top: destination === "bottom"
        ? document.documentElement.scrollHeight
        : 0,
      behavior: "smooth"
    });
  };

  const resetGesture = () => {
    activePointer = null;
    stopScroll();
  };

  document.addEventListener("pointerdown", (event) => {
    if (!event.isPrimary) return;
    if (isInteractive(event.target)) return;

    const now = Date.now();
    const isDoubleTap =
      now - lastTapTime <= DOUBLE_TAP_DELAY &&
      lastTapTarget === event.target;

    lastTapTime = now;
    lastTapTarget = event.target;

    if (!isDoubleTap) return;

    // Start drag-scroll only on genuinely blank elements
    if (!isBlankArea(event.target)) return;

    activePointer = event.pointerId;
    previousY = event.clientY;

    // Stop browser text selection during this gesture only
    event.target.setPointerCapture?.(event.pointerId);
  });

  document.addEventListener("pointermove", (event) => {
    if (activePointer !== event.pointerId) return;

    const deltaY = event.clientY - previousY;
    previousY = event.clientY;

    if (Math.abs(deltaY) < MOVE_THRESHOLD) return;

    // Finger/mouse upward = page moves down
    velocity = Math.max(
      -MAX_SPEED,
      Math.min(MAX_SPEED, -deltaY * SPEED_FACTOR)
    );

    startScroll();
  });

  document.addEventListener("pointerup", (event) => {
    if (activePointer !== event.pointerId) return;
    resetGesture();
  });

  document.addEventListener("pointercancel", resetGesture);
  document.addEventListener("lostpointercapture", resetGesture);

  // Double-click jump for mouse users
  document.addEventListener("dblclick", (event) => {
    if (isInteractive(event.target)) return;

    const zone = getZone(event.clientY);
    if (!zone) return;

    if (zone === "top") jumpTo("bottom");
    else jumpTo("top");
  });

  // Double-tap jump for touch users
  document.addEventListener("touchend", (event) => {
    if (event.changedTouches.length !== 1) return;

    const touch = event.changedTouches[0];
    const zone = getZone(touch.clientY);

    if (!zone) return;
  }, { passive: true });

})();
