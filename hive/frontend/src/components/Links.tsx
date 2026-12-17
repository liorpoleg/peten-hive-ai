import MuiButton from "@mui/material/Button";
import MuiButtonBase from "@mui/material/ButtonBase";
import MuiIconButton from "@mui/material/IconButton";
import MuiLink from "@mui/material/Link";
import MuiListItemButton from "@mui/material/ListItemButton";
import MuiMenuItem, { MenuItemProps } from "@mui/material/MenuItem";
import MuiTab from "@mui/material/Tab";
import { createLink } from "@tanstack/react-router";
import React from "react";

const MuiMenuItemLink = React.forwardRef<HTMLAnchorElement, MenuItemProps<"a">>(
  (props, ref) => <MuiMenuItem ref={ref} component="a" {...props} />,
);
MuiMenuItemLink.displayName = "MenuItem";

export const ButtonBase = createLink(MuiButtonBase);
export const Link = createLink(MuiLink);
export const Tab = createLink(MuiTab);
export const IconButton = createLink(MuiIconButton);
export const Button = createLink(MuiButton);
export const ListItemButton = createLink(MuiListItemButton);
export const MenuItem = createLink(MuiMenuItemLink);
