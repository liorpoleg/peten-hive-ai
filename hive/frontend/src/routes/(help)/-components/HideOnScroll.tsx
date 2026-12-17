import { useCallback, useEffect, useRef, useState } from "react";

export const useHideOnScroll = <T extends HTMLElement, Y extends HTMLElement>() => {
  const [show, setShow] = useState(true);
  const [overrideShow, setOverrideShow] = useState(false);
  const [lastScrollTop, setLastScrollTop] = useState(0);
  const scrollableRef = useRef<T>(null);
  const headerRef = useRef<Y>(null);

  const controlNavbar = useCallback(() => {
    if (scrollableRef.current) {
      const currentScrollTop = scrollableRef.current.scrollTop;
      // scroll down - hide the navbar
      // scroll up - show the navbar
      setShow(currentScrollTop <= lastScrollTop);

      // remember current page location to use in the next move
      setLastScrollTop(currentScrollTop);
    }
  }, [lastScrollTop]);

  const mouseEnter = useCallback(() => {
    setOverrideShow(true);
  }, []);
  const mouseLeave = useCallback(() => {
    setOverrideShow(false);
  }, []);
  useEffect(() => {
    if (scrollableRef.current && headerRef.current) {
      const scrollable = scrollableRef.current;
      const header = headerRef.current;
      scrollable.addEventListener("scroll", controlNavbar);
      header.addEventListener("mouseenter", mouseEnter);
      header.addEventListener("mouseleave", mouseLeave);

      return () => {
        scrollable.removeEventListener("scroll", controlNavbar);
        header.removeEventListener("mouseenter", mouseEnter);
        header.removeEventListener("mouseleave", mouseLeave);
      };
    }
  }, [controlNavbar, mouseEnter, mouseLeave]);

  return [overrideShow || show, scrollableRef, headerRef] as const;
};
