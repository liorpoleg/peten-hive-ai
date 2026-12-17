import TuneIcon from "@mui/icons-material/Tune";
import Box from "@mui/material/Box";
import Collapse from "@mui/material/Collapse";
import Grid from "@mui/material/Grid";
import IconButton from "@mui/material/IconButton";
import { ReactNode } from "react";

import { TitleStack } from "src/components/TitleStack";

import { ExpandIcon } from "./ExpandIcon";

export interface CollapsibleFilterProps {
  title?: ReactNode;
  filtersExpanded: boolean;
  setFiltersExpanded: (expanded: boolean) => void;
  expandable?: boolean;
  isContentExpanded?: boolean;
  setIsContentExpanded?: (isContentCollapsed: boolean) => void;
  children?: ReactNode;
  extraButtons?: ReactNode;
}

export const CollapsibleFilter = ({
  title,
  filtersExpanded,
  setFiltersExpanded,
  expandable = true,
  isContentExpanded,
  setIsContentExpanded,
  children,
  extraButtons,
}: CollapsibleFilterProps) => {
  const toggleFilters = () => {
    setFiltersExpanded(!filtersExpanded);
  };

  return (
    <Box sx={{ mb: 2 }}>
      <TitleStack justifyContent="space-between">
        <TitleStack sx={{ width: "auto" }}>
          {title}
          {isContentExpanded !== undefined && setIsContentExpanded && (
            <IconButton
              onClick={() => {
                if (isContentExpanded && filtersExpanded) toggleFilters();
                setIsContentExpanded(!isContentExpanded);
              }}
            >
              <ExpandIcon expanded={isContentExpanded} />
            </IconButton>
          )}
        </TitleStack>
        {isContentExpanded !== false && (
          <Grid container sx={{ width: "auto", alignItems: "center" }}>
            {expandable && children && (
              <Grid>
                <IconButton onClick={toggleFilters}>
                  <TuneIcon />
                </IconButton>
              </Grid>
            )}
            {extraButtons}
          </Grid>
        )}
      </TitleStack>
      {children && (
        <Collapse in={filtersExpanded} timeout="auto" unmountOnExit>
          <Grid
            container
            spacing={2}
            size={12}
            sx={{ justifyContent: "space-between", my: 2 }}
          >
            {children}
          </Grid>
        </Collapse>
      )}
    </Box>
  );
};
