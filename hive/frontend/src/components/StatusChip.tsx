import Chip, { ChipProps } from "@mui/material/Chip";

import { sxAsArray } from "src/utils/sxAsArray";

export const StatusChip = ({ sx, ...props }: ChipProps) => (
  <Chip
    {...props}
    sx={[
      {
        "& .MuiChip-label": { pl: 1 },
        "& .MuiSvgIcon-root": { ml: 0.5 },
      },
      ...sxAsArray(sx),
    ]}
  />
);
