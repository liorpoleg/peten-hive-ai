import CloseIcon from "@mui/icons-material/Close";
import Box from "@mui/material/Box";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import Divider from "@mui/material/Divider";
import { FadeProps } from "@mui/material/Fade";
import IconButton from "@mui/material/IconButton";
import Stack from "@mui/material/Stack";
import { Property } from "csstype";
import { motion, AnimatePresence } from "framer-motion";
import {
  ReactNode,
  useEffect,
  useRef,
  forwardRef,
  useState,
  useImperativeHandle,
} from "react";

// We use a custom fade component because of https://github.com/mui/material-ui/issues/32286
// which sometimes causes dialogs not to close correctly.
export const FramerFade = forwardRef<HTMLDivElement, FadeProps>((props, ref) => {
  const { in: open, children, onEnter, onExited, onFocus } = props;
  const nodeRef = useRef<HTMLDivElement>(null);
  // Track if this is the first mount
  const [isFirstMount, setIsFirstMount] = useState(true);

  useEffect(() => {
    if (open) {
      // Pass isAppearing as true only on first mount
      // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
      onEnter?.(nodeRef.current!, isFirstMount);
      setIsFirstMount(false);
    }
  }, [open, onEnter, isFirstMount]);

  // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
  useImperativeHandle(ref, () => nodeRef.current!, []);

  return (
    <AnimatePresence
      onExitComplete={() => {
        // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
        onExited?.(nodeRef.current!);
      }}
    >
      {open && (
        <motion.div
          ref={nodeRef}
          tabIndex={-1}
          role="dialog"
          aria-modal="true"
          onFocus={onFocus}
          initial={{ opacity: 0 }}
          animate={{
            opacity: 1,
            transition: {
              duration: 225 / 1000,
              ease: "easeInOut",
            },
          }}
          exit={{
            opacity: 0,
            transition: {
              duration: 300 / 1000,
              ease: "easeInOut",
            },
          }}
          style={{
            height: "100%",
          }}
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  );
});

// Add display name for dev tools
FramerFade.displayName = "FramerFade";

export const ClosableDialog = ({
  name,
  children,
  open,
  onClose,
  minWidth = 30,
  minHeight = 0,
  titleDirection = "inherit",
  extraButtons = null,
  withDivider = true,
  showContent = true,
  withCloseIcon = true,
  dialogActions = null,
}: {
  children: ReactNode;
  name: ReactNode;
  open: boolean;
  onClose: () => void;
  minWidth?: number;
  minHeight?: number;
  titleDirection?: Property.Direction;
  extraButtons?: ReactNode;
  withDivider?: boolean;
  showContent?: boolean;
  withCloseIcon?: boolean;
  dialogActions?: ReactNode;
}) => (
  <Dialog
    open={open}
    onClose={onClose}
    slotProps={{
      paper: {
        sx: {
          minWidth: `${minWidth}vw`,
          minHeight: `${minHeight}vh`,
        },
      },
    }}
    slots={{
      transition: FramerFade,
    }}
  >
    <ClosableDialogTitle
      onClose={onClose}
      extraButtons={extraButtons}
      direction={titleDirection}
      withCloseIcon={withCloseIcon}
    >
      {name}
    </ClosableDialogTitle>
    {withDivider && <Divider />}
    {showContent && (
      <DialogContent sx={{ position: "relative" }}>
        {children}
        {dialogActions && <DialogActions>{dialogActions}</DialogActions>}
      </DialogContent>
    )}
  </Dialog>
);

export const ClosableDialogTitle = ({
  children,
  onClose,
  direction = "inherit",
  extraButtons = null,
  withCloseIcon = true,
}: {
  children: ReactNode;
  onClose: () => void;
  direction?: Property.Direction;
  extraButtons?: ReactNode;
  withCloseIcon?: boolean;
}) => (
  <DialogTitle sx={{ lineHeight: "3em" }}>
    <Stack
      sx={{ width: "100%", direction }}
      spacing={2}
      direction="row"
      justifyContent="space-between"
    >
      <Box sx={{ flexGrow: 3 }}>{children}</Box>
      {extraButtons}
      {withCloseIcon && (
        <Box>
          <IconButton edge="start" color="inherit" onClick={onClose}>
            <CloseIcon />
          </IconButton>
        </Box>
      )}
    </Stack>
  </DialogTitle>
);
