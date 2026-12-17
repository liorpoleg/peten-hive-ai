import IconButton from "@mui/material/IconButton";
import Menu from "@mui/material/Menu";
import Popover from "@mui/material/Popover";
import Tooltip from "@mui/material/Tooltip";
import { ReactNode, useState } from "react";
export const AppBarMenu = ({
  icon,
  children,
  onClick,
  title,
  popover = false,
}: {
  icon: ReactNode;
  children: (onClose: () => void) => ReactNode;
  onClick?: () => void;
  title: string;
  popover?: boolean;
}) => {
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);

  const handleMenu = (event: React.MouseEvent<HTMLElement>) => {
    setAnchorEl(event.currentTarget);
  };

  const MenuComponent = popover ? Popover : Menu;

  const handleClose = () => {
    setAnchorEl(null);
  };

  return (
    <>
      <Tooltip title={title}>
        <IconButton size="large" color="inherit" onClick={onClick ?? handleMenu}>
          {icon}
        </IconButton>
      </Tooltip>
      <MenuComponent
        anchorEl={anchorEl}
        anchorOrigin={{
          vertical: "bottom",
          horizontal: "left",
        }}
        keepMounted
        transformOrigin={{
          vertical: "top",
          horizontal: "left",
        }}
        open={Boolean(anchorEl)}
        onClose={handleClose}
      >
        {children(handleClose)}
      </MenuComponent>
    </>
  );
};
