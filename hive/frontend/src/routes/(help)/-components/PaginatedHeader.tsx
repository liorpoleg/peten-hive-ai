import NavigateBeforeIcon from "@mui/icons-material/NavigateBefore";
import NavigateNextIcon from "@mui/icons-material/NavigateNext";
import Grid from "@mui/material/Grid";
import IconButton from "@mui/material/IconButton";
import Typography from "@mui/material/Typography";

import {
  CollapsibleFilter,
  CollapsibleFilterProps,
} from "src/components/CollapsibleFilter";

export const PaginatedHeader = ({
  name,
  rank,
  amount,
  offset,
  count,
  setOffset,
  expandable = true,
  children,
  filtersExpanded,
  setFiltersExpanded,
  extraButtons,
  expanded,
  setExpanded,
}: Omit<CollapsibleFilterProps, "title"> & {
  name: string;
  rank: "h3" | "h4";
  amount: number;
  offset: number;
  count: number | undefined;
  setOffset: (offset: number) => void;
  expanded: boolean;
  setExpanded?: (expanded: boolean) => void;
}) => (
  <CollapsibleFilter
    title={<Typography variant={rank}>{name}</Typography>}
    filtersExpanded={filtersExpanded}
    setIsContentExpanded={setExpanded}
    isContentExpanded={expanded}
    setFiltersExpanded={setFiltersExpanded}
    expandable={expandable}
    extraButtons={
      <>
        {extraButtons}
        <Grid>
          <IconButton
            onClick={() => {
              setOffset(offset - amount);
            }}
            disabled={offset - amount < 0}
          >
            <NavigateBeforeIcon />
          </IconButton>
        </Grid>
        <Grid>
          <IconButton
            onClick={() => {
              setOffset(offset + amount);
            }}
            disabled={count ? offset + amount >= count : true}
          >
            <NavigateNextIcon />
          </IconButton>
        </Grid>
      </>
    }
  >
    {children}
  </CollapsibleFilter>
);
