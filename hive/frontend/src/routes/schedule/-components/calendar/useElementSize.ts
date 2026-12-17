import { useLayoutEffect, useRef, useState } from "react";

import type { ContainerSize } from "./types";

interface ElementMeasure {
  size: ContainerSize;
  fontSize: number;
}

export const useElementSize = <T extends HTMLElement>() => {
  const ref = useRef<T>(null);
  const [measure, setMeasure] = useState<ElementMeasure>({
    size: { width: 0, height: 0 },
    fontSize: 16,
  });

  useLayoutEffect(() => {
    if (!ref.current) return;

    const readFontSize = () => {
      if (!ref.current) return 16;
      return parseFloat(getComputedStyle(ref.current).fontSize) || 16;
    };
    // Measure synchronously before paint to avoid a flash of the wrong
    // variant when the component (re)mounts (e.g. after drag-and-drop).
    const rect = ref.current.getBoundingClientRect();
    if (rect.width > 0 || rect.height > 0) {
      setMeasure({
        size: { width: rect.width, height: rect.height },
        fontSize: readFontSize(),
      });
    }

    const observer = new ResizeObserver(([entry]) => {
      const { width, height } = entry.contentRect;
      setMeasure({
        size: { width, height },
        fontSize: readFontSize(),
      });
    });

    observer.observe(ref.current);
    return () => {
      observer.disconnect();
    };
  }, []);

  return { ref, ...measure };
};
