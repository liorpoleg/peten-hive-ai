import DownloadIcon from "@mui/icons-material/Download";
import Box from "@mui/material/Box";
import CardContent from "@mui/material/CardContent";
import Divider from "@mui/material/Divider";
import Typography from "@mui/material/Typography";
import { ReactNode, useState } from "react";

import {
  useAssignmentsResponsesStudentFilesRetrieveHook,
  useCourseExercisesFieldsListSuspense,
  useManagementUsersRetrieveSuspense,
} from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import {
  AssignmentResponse as AssignmentResponseType,
  AssignmentResponseTypeEnum,
  FormFieldTypeEnum,
} from "src/backend/api/core.schemas";
import { Boundary } from "src/components/Boundary";
import { DearStudent } from "src/components/DearStudent";
import { DownloadButton } from "src/components/DownloadButton";
import { Markdown } from "src/components/Markdown";
import { ResponseAvatar, ResponseHeader } from "src/components/ResponseHeader";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

import { AutochecksButton } from "./AutoCheckButtons";

export const AssignmentResponse = ({
  children,
  response,
  threadId,
  exerciseId,
  userId,
}: {
  children: (onClose: () => void) => ReactNode;
  response: AssignmentResponseType;
  threadId: number;
  exerciseId: number;
  userId: number;
}) => {
  const downloadAttachment = useAssignmentsResponsesStudentFilesRetrieveHook();

  const [edit, setEdit] = useState(false);

  const { data: user } = useManagementUsersRetrieveSuspense(response.user);
  const { data: fields } = useCourseExercisesFieldsListSuspense(exerciseId);

  const { isHanich } = useImmutableUserData();
  return (
    <ResponseAvatar response={response}>
      <ResponseHeader
        editHandler={() => {
          setEdit(true);
        }}
        response={response}
        fontSize="0.75em"
        customActions={
          !!response.autocheck_statuses &&
          response.response_type == AssignmentResponseTypeEnum.Submission && (
            <AutochecksButton
              statuses={response.autocheck_statuses}
              id={response.id}
              threadId={threadId}
            />
          )
        }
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
            py: 0,
            pt: 1,
          }}
        >
          {response.dear_student && response.contents.length && (
            <DearStudent userId={userId} />
          )}
          {fields
            // Filter staff only fields
            .filter(
              (field) =>
                (user.clearance == Clearance.Hanich
                  ? field.hanich_responses
                  : field.staff_responses) &&
                (!field.segel_only || user.clearance >= Clearance.Checker),
            )
            // Filter group fields
            .filter(
              (field) =>
                isHanich ||
                !field.groups ||
                field.groups.length == 0 ||
                user.clearance != Clearance.Hanich ||
                field.groups.some((group) => (user.classes ?? []).includes(group)),
            )
            .map((field, i) => {
              const content = response.contents.find(
                (r) => field.id == r.field,
              )?.content;
              return (
                <Box key={field.id}>
                  {!(
                    response.contents.length == 1 &&
                    !field.segel_only &&
                    field.name == "Comment"
                  ) && (
                    <Typography
                      variant="h5"
                      sx={{
                        opacity: field.segel_only ? 0.25 : 1,
                        mt: i == 0 ? 0 : 1,
                      }}
                    >
                      {field.name} {field.segel_only && <i>(Segel Only)</i>}
                    </Typography>
                  )}
                  {field.description && (
                    <Markdown
                      sx={{
                        fontStyle: "italic",
                        opacity: field.segel_only ? 0.25 : 0.6,
                      }}
                    >
                      {field.description}
                    </Markdown>
                  )}
                  {field.has_value &&
                    (field.type == FormFieldTypeEnum.multiple &&
                    field.choices &&
                    content ? (
                      <Typography>{field.choices[parseInt(content, 10)]}</Typography>
                    ) : field.type == FormFieldTypeEnum.multiResponse &&
                      field.choices &&
                      content ? (
                      <div>
                        {content.split(",").map((choice) => (
                          <Typography key={choice}>
                            {field.choices?.[parseInt(choice, 10)] ??
                              "Choice not found"}
                          </Typography>
                        ))}
                      </div>
                    ) : content ? (
                      <Markdown
                        sx={{
                          opacity: field.segel_only ? 0.25 : 1,
                          mt: 0.5,
                        }}
                      >
                        {content}
                      </Markdown>
                    ) : (
                      <Typography sx={{ opacity: field.segel_only ? 0.25 : 1 }}>
                        <i>No comment.</i>
                      </Typography>
                    ))}
                </Box>
              );
            })}
          {response.file_name && (
            <DownloadButton
              callback={() => downloadAttachment(threadId, response.id)}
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
