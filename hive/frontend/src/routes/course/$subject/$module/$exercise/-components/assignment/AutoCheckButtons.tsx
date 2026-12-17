import ApartmentIcon from "@mui/icons-material/Apartment";
import AutoFixHighIcon from "@mui/icons-material/AutoFixHigh";
import CheckCircleIcon from "@mui/icons-material/CheckCircle";
import ConstructionIcon from "@mui/icons-material/Construction";
import ErrorIcon from "@mui/icons-material/Error";
import HelpIcon from "@mui/icons-material/Help";
import PendingIcon from "@mui/icons-material/Pending";
import ReplayIcon from "@mui/icons-material/Replay";
import SendIcon from "@mui/icons-material/Send";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Card from "@mui/material/Card";
import CardContent from "@mui/material/CardContent";
import CardHeader from "@mui/material/CardHeader";
import Collapse from "@mui/material/Collapse";
import DialogContentText from "@mui/material/DialogContentText";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";
import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import vscDarkPlus from "react-syntax-highlighter/dist/cjs/styles/prism/vsc-dark-plus";
import Prism from "react-syntax-highlighter/dist/esm/prism";

import { useAssignmentsResponsesRerunAutochecksCreate } from "src/backend/api/core";
import { ActionEnum, Status as StatusType } from "src/backend/api/core.schemas";
import { ClosableDialog } from "src/components/ClosableDialog";
import { ExpandIcon } from "src/components/ExpandIcon";
import { formatDate } from "src/utils/formatDate";

const StatusIcon = ({
  status,
  fontSize = "medium",
  key,
}: {
  status: ActionEnum;
  fontSize?: "large" | "medium";
  key?: string;
}) => {
  switch (status) {
    case ActionEnum.Handling:
      return <PendingIcon fontSize={fontSize} color="info" key={key} />;
    case ActionEnum.No_Check:
      return <HelpIcon fontSize={fontSize} color="disabled" key={key} />;
    case ActionEnum.Built:
      return <ConstructionIcon fontSize={fontSize} color="warning" key={key} />;
    case ActionEnum.Finished:
      return <ApartmentIcon fontSize={fontSize} color="warning" key={key} />;
    case ActionEnum.Success:
      return <CheckCircleIcon fontSize={fontSize} color="success" key={key} />;
    case ActionEnum.Sending:
      return <SendIcon fontSize={fontSize} color="success" key={key} />;
    case ActionEnum.Error:
      return <ErrorIcon fontSize={fontSize} color="error" key={key} />;
  }
};

const RerunButton = ({
  id,
  threadId,
  title,
}: {
  id: number;
  threadId: number;
  title: string;
}) => {
  const [sure, setSure] = useState(false);

  const mutation = useAssignmentsResponsesRerunAutochecksCreate();
  const queryClient = useQueryClient();
  return (
    <>
      <Tooltip title={title}>
        <IconButton
          onClick={() => {
            setSure(true);
          }}
        >
          <ReplayIcon />
        </IconButton>
      </Tooltip>
      <ClosableDialog
        name="Heads Up!"
        open={sure}
        onClose={() => {
          setSure(false);
        }}
        withDivider={false}
        withCloseIcon={false}
        minWidth={0}
        dialogActions={
          <>
            <Button
              variant="contained"
              onClick={() => {
                setSure(false);
                mutation.mutate(
                  { id, parentId: threadId },
                  {
                    onSuccess: () => {
                      queryClient.invalidateQueries({
                        queryKey: [
                          "api",
                          "core",
                          "assignments",
                          threadId,
                          "responses",
                        ],
                      });
                    },
                  },
                );
              }}
            >
              Re-Run
            </Button>
            <Button
              variant="outlined"
              onClick={() => {
                setSure(false);
              }}
            >
              Cancel
            </Button>
          </>
        }
      >
        <DialogContentText>
          Are you sure you want to re-run autochecks for this response?
        </DialogContentText>
      </ClosableDialog>
    </>
  );
};

const Status = ({ status }: { status: StatusType }) => {
  const [open, setOpen] = useState(false);
  return (
    <Card sx={{ m: 1 }} elevation={2}>
      <CardHeader
        action={
          status.payload && (
            <IconButton
              color="inherit"
              onClick={() => {
                setOpen(!open);
              }}
            >
              <ExpandIcon expanded={open} />
            </IconButton>
          )
        }
        avatar={<StatusIcon status={status.action} fontSize="large" />}
        title={status.action}
        slotProps={{
          title: { variant: "subtitle1" },
          subheader: { variant: "subtitle2" },
        }}
        subheader={formatDate(new Date(status.time))}
      />

      {status.payload && (
        <Collapse in={open} unmountOnExit>
          <CardContent sx={{ whiteSpace: "pre-wrap" }}>
            <Prism
              language="json"
              style={vscDarkPlus}
              customStyle={{
                border: "none",
                borderRadius: "0",
                background: "none",
                padding: 0,
                margin: 0,
              }}
              codeTagProps={{
                style: {
                  fontSize: "16px",
                  lineHeight: "1.5em",
                  fontFamily: "monospace",
                },
              }}
            >
              {status.payload}
            </Prism>
          </CardContent>
        </Collapse>
      )}
    </Card>
  );
};

export const AutochecksButton = ({
  statuses,
  id,
  threadId,
}: {
  statuses: readonly StatusType[];
  id: number;
  threadId: number;
}) => {
  const [expanded, setExpanded] = useState(false);

  const checked = statuses.length > 0;
  const success = statuses.find((status) => status.action == ActionEnum.Success);

  const error = statuses.find((status) => status.action == ActionEnum.Error);

  return (
    <>
      <Tooltip title={checked ? "View Autocheck Logs" : ""}>
        <IconButton
          onClick={() => {
            setExpanded(!expanded);
          }}
          disabled={!checked}
        >
          <AutoFixHighIcon
            color={success ? "success" : error ? "error" : "inherit"}
          />
        </IconButton>
      </Tooltip>
      {!checked && (
        <RerunButton id={id} threadId={threadId} title="Trigger Autochecks" />
      )}
      <ClosableDialog
        name="AutoChecks"
        extraButtons={
          <Box>
            <RerunButton id={id} threadId={threadId} title="Re-Run Autochecks" />
          </Box>
        }
        open={expanded}
        onClose={() => {
          setExpanded(false);
        }}
        minWidth={50}
      >
        {statuses.map((status) => (
          <Status key={status.id} status={status} />
        ))}
      </ClosableDialog>
    </>
  );
};
