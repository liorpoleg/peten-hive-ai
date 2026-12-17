import AutoAwesomeIcon from "@mui/icons-material/AutoAwesome";
import Button from "@mui/material/Button";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";

import {
  useAIHelpCapabilities,
  useDraftHelpReply,
} from "src/backend/api/hiveAI";
import { GenericError } from "src/backend/api/useFetcher";

const unavailableMessage = "AI drafting is unavailable for this course.";

export const DraftHelpReplyButton = ({
  helpId,
  contents,
  setContents,
}: {
  helpId: number;
  contents: string;
  setContents: (contents: string) => void;
}) => {
  const aiEnabled = import.meta.env.HIVE_ENABLE_AI == "True";
  const capabilities = useAIHelpCapabilities(aiEnabled);
  const draft = useDraftHelpReply();

  if (!aiEnabled || capabilities.data?.help_reply.enabled === false) {
    return null;
  }

  const hasContents = contents.trim().length > 0;
  const unavailable =
    capabilities.isError || capabilities.data?.help_reply.available === false;
  const error = draft.error as GenericError | null;
  const message = error?.errors[0]?.detail;
  const tooltip = hasContents
    ? "Clear the current reply before drafting with AI."
    : message ?? (unavailable ? unavailableMessage : "Draft a reply with AI");

  return (
    <>
      <Tooltip title={tooltip}>
        <span>
          <Button
            color="secondary"
            disabled={
              hasContents || unavailable || capabilities.isLoading || draft.isPending
            }
            loading={draft.isPending}
            onClick={() => {
              draft.mutate(helpId, {
                onSuccess: (response) => {
                  setContents(response.draft);
                },
              });
            }}
            size="small"
            startIcon={<AutoAwesomeIcon />}
            variant="outlined"
          >
            Draft with AI
          </Button>
        </span>
      </Tooltip>
      {message && (
        <Typography color="error" variant="caption">
          {message}
        </Typography>
      )}
    </>
  );
};
