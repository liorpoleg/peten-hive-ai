import Button from "@mui/material/Button";
import DialogContentText from "@mui/material/DialogContentText";
import Tooltip from "@mui/material/Tooltip";
import { useEffect, useState } from "react";

import { useImmutableUserData } from "src/routes/login/-components/hooks";

import { ClosableDialog } from "./ClosableDialog";

export const ThreadResponse = ({
  checkerId,
  checkerName,
  onClick,
  showPopupOnOverride,
  isActive = true,
}: {
  checkerId: undefined | null | number;
  checkerName: undefined | null | string;
  onClick: () => void;
  showPopupOnOverride?: undefined | null | boolean;
  isActive?: boolean;
}) => {
  const { id } = useImmutableUserData();

  const [genericDialog, setGenericDialog] = useState(false);

  useEffect(() => {
    if (genericDialog && (!checkerId || checkerId == id)) {
      setGenericDialog(false);
    }
  }, [checkerId, checkerName, genericDialog, id]);

  return (
    <>
      <ClosableDialog
        name="Heads Up!"
        open={genericDialog}
        onClose={() => {
          setGenericDialog(false);
        }}
        dialogActions={
          <>
            <Button
              variant="outlined"
              onClick={() => {
                setGenericDialog(false);
                onClick();
              }}
              color="error"
            >
              Override
            </Button>
            <Button
              variant="outlined"
              onClick={() => {
                setGenericDialog(false);
              }}
            >
              Cancel
            </Button>
          </>
        }
        minWidth={0}
        withDivider={false}
        withCloseIcon={false}
      >
        <DialogContentText>
          You are about to override <strong>{checkerName ?? "Someone"}</strong> in
          responding
        </DialogContentText>
      </ClosableDialog>

      {checkerId ? (
        id == checkerId ? (
          <Tooltip title="You are responding, click to cancel">
            <Button onClick={onClick} color="primary" sx={{ width: "100%" }}>
              Responding...
            </Button>
          </Tooltip>
        ) : (
          <Tooltip
            title={`${
              checkerName ?? "Someone"
            } is currently responding, click to override`}
          >
            <Button
              onClick={
                showPopupOnOverride
                  ? () => {
                      setGenericDialog(true);
                    }
                  : onClick
              }
              color="error"
              sx={{ width: "100%" }}
            >
              {checkerName ?? "Someone"} is responding...
            </Button>
          </Tooltip>
        )
      ) : (
        <Tooltip title="Starting response shows others you're on this">
          <Button
            onClick={onClick}
            color="primary"
            sx={{
              width: "100%",
              transition: "opacity 0.2s ease-in-out",
              opacity: isActive ? 1 : 0.2,
            }}
          >
            Start Responding
          </Button>
        </Tooltip>
      )}
    </>
  );
};
