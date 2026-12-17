import AutoAwesomeIcon from "@mui/icons-material/AutoAwesome";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";

/** Leave the SPA for the server-rendered AI administration surface. */
export const AISettings = () => (
  <Tooltip title="AI Settings">
    <IconButton
      aria-label="AI Settings"
      color="inherit"
      component="a"
      href="/ai/"
      size="large"
    >
      <AutoAwesomeIcon />
    </IconButton>
  </Tooltip>
);
