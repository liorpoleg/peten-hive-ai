import DownloadIcon from "@mui/icons-material/Download";
import Box from "@mui/material/Box";
import CardContent from "@mui/material/CardContent";
import Divider from "@mui/material/Divider";
import { ReactNode, useState } from "react";

import { useHelpResponsesStudentFilesRetrieveHook } from "src/backend/api/core";
import { HelpResponse as HelpResponseType } from "src/backend/api/core.schemas";
import { Boundary } from "src/components/Boundary";
import { DearStudent } from "src/components/DearStudent";
import { DownloadButton } from "src/components/DownloadButton";
import { Markdown } from "src/components/Markdown";
import { ResponseAvatar, ResponseHeader } from "src/components/ResponseHeader";

export const HelpResponse = ({
  children,
  response,
  parentId,
  userId,
}: {
  children: (onClose: () => void) => ReactNode;
  response: HelpResponseType;
  parentId: number;
  userId: number;
}) => {
  const downloadAttachment = useHelpResponsesStudentFilesRetrieveHook();
  const [edit, setEdit] = useState(false);

  return (
    <ResponseAvatar response={response} size={50}>
      <ResponseHeader
        editHandler={() => {
          setEdit(true);
        }}
        response={response}
        fontSize="0.75em"
        isAssignmentResponse={false}
        p={1.5}
      />
      <Divider variant="middle" />
      {edit ? (
        <Box sx={{ m: 2, minHeight: 40, position: "relative" }}>
          <Boundary ui spinner>
            {children(() => {
              setEdit(false);
            })}
          </Boundary>
        </Box>
      ) : (
        <CardContent
          sx={{
            opacity: response.segel_only ? 0.25 : undefined,
            p: 1.5,
            ":last-child": { pb: 1.5 },
          }}
        >
          {response.dear_student && response.contents && (
            <DearStudent userId={userId} />
          )}
          {response.contents ? (
            <Markdown>{response.contents}</Markdown>
          ) : (
            <i style={{ display: "block" }}>No comment.</i>
          )}
          {response.file_name && (
            <DownloadButton
              callback={() => downloadAttachment(parentId, response.id)}
              filename={response.file_name}
              tooltip="Download Attachment"
              startIcon={<DownloadIcon />}
              sx={{ mt: 1, textTransform: "none" }}
              variant="outlined"
            >
              {response.file_name}
            </DownloadButton>
          )}
        </CardContent>
      )}
    </ResponseAvatar>
  );
};
