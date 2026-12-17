import Box from "@mui/material/Box";
import Card from "@mui/material/Card";
import Typography from "@mui/material/Typography";
import { motion } from "framer-motion";
import { ReactNode, Ref, forwardRef, useCallback, useEffect, useRef } from "react";
import { useThrottledCallback } from "use-debounce";

export const BaseCardGrid = forwardRef(
  (
    { children, min = 350 }: { children: ReactNode; min?: number },
    ref: Ref<HTMLDivElement>,
  ) => (
    <Box
      sx={{
        display: "grid",
        gridTemplateColumns: `repeat( auto-fit, minmax(${min}px, 1fr))`,
        gap: 2,
        pl: "5px",
        width: "100%",
      }}
      ref={ref}
    >
      {children}
    </Box>
  ),
);

BaseCardGrid.displayName = "BaseCardGrid";

export const CardGrid = ({
  notFoundText,
  count,
  offset,
  amount,
  rows,
  setAmount,
  children,
}: {
  notFoundText: string;
  count: number;
  offset: number;
  amount: number;
  rows: number;
  setAmount: (amount: number) => void;
  children?: ReactNode;
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const gridRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const element = containerRef.current;
    if (!element) return;
    element.scrollLeft = 5;
  }, [children]);

  const onResize = useThrottledCallback(
    useCallback(() => {
      const element = gridRef.current;
      if (!element) return;
      const computedStyles = window.getComputedStyle(element);
      const itemsPerRow = computedStyles
        .getPropertyValue("grid-template-columns")
        .split(" ").length;
      const totalItems = itemsPerRow * rows;
      setAmount(totalItems);
    }, [rows, setAmount]),
    200,
  );

  useEffect(() => {
    const element = gridRef.current;
    if (!element) return;
    const observer = new ResizeObserver(onResize);
    observer.observe(element);
    return () => {
      observer.disconnect();
    };
  }, [onResize]);

  return (
    <Box
      sx={{
        width: "100%",
        "&::-webkit-scrollbar": { display: "none" },
      }}
      ref={containerRef}
    >
      <BaseCardGrid ref={gridRef}>{children}</BaseCardGrid>
      <Typography
        variant="caption"
        sx={{ opacity: 0.5, width: "100%", display: "block", mt: 2, ml: "5px" }}
      >
        {count > 0
          ? `Viewing ${offset + 1}-${offset + amount} of ${count} matched`
          : notFoundText}
      </Typography>
    </Box>
  );
};

export const CardGridItem = forwardRef(
  (
    { children, opacity = 1 }: { children?: ReactNode; opacity?: number },
    ref: Ref<HTMLDivElement>,
  ) => (
    <motion.div
      ref={ref}
      layout
      variants={{
        initial: {
          scale: 0.95,
          zIndex: -1,
        },
        animate: {
          scale: 1,
          zIndex: 0,
        },
        exit: {
          scale: 0.95,
          zIndex: -1,
        },
      }}
      initial="initial"
      animate="animate"
      exit="exit"
      style={{
        transformOrigin: "0 0 0",
        opacity,
      }}
      transition={{ duration: 200, type: "spring", stiffness: 100 }}
    >
      <Card elevation={1}>{children}</Card>
    </motion.div>
  ),
);
CardGridItem.displayName = "CardGridItem";
