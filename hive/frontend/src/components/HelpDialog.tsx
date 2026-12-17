import SupportIcon from "@mui/icons-material/Support";
import Button from "@mui/material/Button";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { ReactNode, useState } from "react";

import { ClosableDialog } from "./ClosableDialog";

export const HelpDialog = ({
  children,
  title,
}: {
  children: ReactNode;
  title: ReactNode;
}) => {
  const [open, setOpen] = useState(false);

  const handleClickOpen = () => {
    setOpen(true);
  };

  const handleClose = () => {
    setOpen(false);
  };

  return (
    <>
      <Tooltip title={<>{title} Help</>}>
        <IconButton color="secondary" onClick={handleClickOpen}>
          <SupportIcon />
        </IconButton>
      </Tooltip>

      <ClosableDialog
        open={open}
        onClose={handleClose}
        name={
          <Typography variant="h5" sx={{ pt: 2 }}>
            {title} Help
          </Typography>
        }
        dialogActions={
          <Button onClick={handleClose} color="secondary">
            Got it, close
          </Button>
        }
        withCloseIcon={false}
      >
        {children}
      </ClosableDialog>
    </>
  );
};
