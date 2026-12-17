import Paper from "@mui/material/Paper";
import { darken, useTheme, SxProps, Theme } from "@mui/material/styles";
import { motion } from "framer-motion";
import { ReactNode } from "react";

import { sxAsArray } from "src/utils/sxAsArray";

export const Item = ({
  color,
  nested = 0,
  top = false,
  children,
  sx,
  defaultColor,
  fixedSize = false,
  overlay = false,
}: {
  color: string | null;
  nested?: number;
  children?: ReactNode;
  sx?: SxProps<Theme> | undefined;
  defaultColor: "secondary" | "primary";
  fixedSize?: boolean;
  overlay?: boolean;
  top?: boolean;
}) => {
  const theme = useTheme();

  return (
    <Paper
      component={motion.div}
      layout="size"
      variants={{
        initial: {
          scale: 0.9,
          opacity: 0,
        },
        animate: {
          scale: 1,
          opacity: 1,
        },
        exit: {
          scale: 0.9,
          opacity: 0,
        },
      }}
      initial={overlay || top ? false : "initial"}
      animate={overlay || top ? false : "animate"}
      exit="exit"
      style={{
        transformOrigin: "0 0 0",
      }}
      transition={{
        type: "spring",
        duration: 0.5,
      }}
      sx={[
        {
          bgcolor: darken(
            color ?? theme.palette[defaultColor].main,
            1 - Math.pow(2, -nested),
          ),
          display: "flex",
          position: "relative",
          justifyContent: "center",
          ...(fixedSize
            ? {
                width: 100,
                height: 100,
                minWidth: 100,
                minHeight: 100,
                overflow: "hidden",
                mx: 1,
                ml: nested == 0 ? 0 : 1,
              }
            : {
                height: "100%",
                width: "fit-content",
                alignItems: "center",
                mx: nested ? 1 : 0,
                ml: nested == 1 ? 0 : nested ? 1 : 0,
                px: 1,
                pb: nested ? 3 : 1.5,
                pt: nested ? 0 : 1.5,
              }),
        },
        ...sxAsArray(sx),
      ]}
    >
      {children}
    </Paper>
  );
};
