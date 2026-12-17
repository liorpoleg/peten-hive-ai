import { SxProps, Theme } from "@mui/material/styles";

export const sxAsArray = (sx: SxProps<Theme> | undefined) =>
  sx ? (Array.isArray(sx) ? sx : [sx]) : ([] as const);
