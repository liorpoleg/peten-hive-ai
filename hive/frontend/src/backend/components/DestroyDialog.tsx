import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import DialogContentText from "@mui/material/DialogContentText";

import { ClosableDialog } from "src/components/ClosableDialog";

export const DestroyDialog = ({
  open,
  onClose,
  onDestroy,
  name,
  isDestroying,
}: {
  open: boolean;
  onClose: () => void;
  onDestroy: () => void;
  name: string;
  isDestroying?: boolean;
}) => (
  <ClosableDialog
    open={open}
    onClose={onClose}
    name="Heads Up!"
    withDivider={false}
    minWidth={0}
    withCloseIcon={false}
    dialogActions={
      <>
        <Button
          variant="outlined"
          onClick={onDestroy}
          color="error"
          loading={!!isDestroying}
        >
          DELETE
        </Button>
        <Button variant="outlined" onClick={onClose}>
          Cancel
        </Button>
      </>
    }
  >
    <DialogContentText>
      Are you sure you want to delete <b>{name}</b>?
    </DialogContentText>
    <DialogContentText sx={{ opacity: 0.5 }}>
      You can restore it later from{" "}
      {import.meta.env.HIVE_TRASH_STAFF_FS === ""
        ? "the trash"
        : import.meta.env.HIVE_TRASH_STAFF_FS}
      .
    </DialogContentText>
    <Box sx={{ m: 2 }} />
  </ClosableDialog>
);
