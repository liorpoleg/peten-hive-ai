import Alert, { AlertColor } from "@mui/material/Alert";
import Portal from "@mui/material/Portal";
import Snackbar from "@mui/material/Snackbar";
import { useEffect, useState } from "react";

export const MessagePrompt = ({
  message,
  onClose,
  severity,
}: {
  message: string;
  onClose: () => void;
  severity: AlertColor;
}) => {
  const [previousMessage, setPreviousMessage] = useState(message);

  useEffect(() => {
    if (message) setPreviousMessage(message);
  }, [message]);

  return (
    <Portal>
      <Snackbar
        open={!!message}
        autoHideDuration={5000}
        sx={{
          left: (theme) => `${theme.spacing(3)} !important`,
        }}
        onClose={onClose}
      >
        <Alert severity={severity} onClose={onClose} sx={{ width: "100%" }}>
          {previousMessage}
        </Alert>
      </Snackbar>
    </Portal>
  );
};

export const ErrorPrompt = ({
  message,
  onClose,
}: {
  message: string;
  onClose: () => void;
}) => <MessagePrompt message={message} onClose={onClose} severity="error" />;
