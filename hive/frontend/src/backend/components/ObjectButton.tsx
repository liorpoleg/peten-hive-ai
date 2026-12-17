import AddCircleIcon from "@mui/icons-material/AddCircle";
import EditIcon from "@mui/icons-material/Edit";
import Button from "@mui/material/Button";
import IconButton from "@mui/material/IconButton";
import { SxProps, Theme } from "@mui/material/styles";
import Tooltip from "@mui/material/Tooltip";
import { ReactNode, useState } from "react";

import { Boundary } from "src/components/Boundary";
import { ClosableDialog } from "src/components/ClosableDialog";

const defaultEmptyList: SxProps<Theme> = [];

export const ObjectButton = ({
  name,
  children,
  icon,
  edit,
  sx = defaultEmptyList,
  customIcon,
  customTitle,
  onClose,
  showButton = true,
  disabled = false,
  color = "primary",
  size,
  minWidth,
  onDialogStateChange,
}: {
  children: (callback: () => void) => ReactNode;
  name: string;
  icon: boolean;
  edit: boolean;
  sx?: SxProps<Theme>;
  customIcon?: ReactNode;
  customTitle?: string;
  onClose?: () => void;
  showButton?: boolean;
  disabled?: boolean;
  color?: "primary" | "inherit";
  size?: "small" | "medium" | "large";
  minWidth?: number;
  onDialogStateChange?: (isOpen: boolean) => void;
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const close = () => {
    setIsOpen(false);
    onDialogStateChange?.(false);
    if (onClose) {
      onClose();
    }
  };
  const open = () => {
    setIsOpen(true);
    onDialogStateChange?.(true);
  };
  const title = customTitle ?? `${edit ? "Edit" : "Create New"} ${name}`;
  return (
    <>
      {showButton &&
        (icon ? (
          <Tooltip title={disabled ? "" : title}>
            <IconButton
              disabled={disabled}
              onClick={open}
              color={color}
              sx={sx}
              size={size}
            >
              {customIcon ?? (edit ? <EditIcon /> : <AddCircleIcon />)}
            </IconButton>
          </Tooltip>
        ) : (
          <Tooltip title={customIcon ? (disabled ? "" : title) : ""}>
            <Button
              disabled={disabled}
              variant="contained"
              color={color}
              onClick={open}
              sx={sx}
            >
              {customIcon ?? title}
            </Button>
          </Tooltip>
        ))}

      <ClosableDialog name={title} open={isOpen} onClose={close} minWidth={minWidth}>
        <Boundary skeleton>{children(close)}</Boundary>
      </ClosableDialog>
    </>
  );
};
