import AddCommentIcon from "@mui/icons-material/AddComment";
import FormControl from "@mui/material/FormControl";
import Grid from "@mui/material/Grid";
import IconButton from "@mui/material/IconButton";
import InputLabel from "@mui/material/InputLabel";
import MenuItem from "@mui/material/MenuItem";
import Select from "@mui/material/Select";
import TextField from "@mui/material/TextField";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import _ from "lodash";
import { useEffect, useState } from "react";
import { useSelector } from "react-redux";

import { useManagementUsersListSuspense } from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import {
  CourseUser,
  HelpTypeEnum,
  VisibilityEnum,
} from "src/backend/api/core.schemas";
import { ChatResponseCreate } from "src/backend/forms/ChatResponse";
import { ClosableDialog } from "src/components/ClosableDialog";
import { ErrorPrompt } from "src/components/MessagePrompt";
import { ObjectSelect } from "src/components/ObjectSelect";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { RootState } from "src/store";

export const CreateChat = ({ userId }: { userId?: number }) => {
  const { id: myId } = useImmutableUserData();
  const [modal, setModal] = useState(false);
  const [user, setUser] = useState<CourseUser | null>(null);
  const [title, setTitle] = useState("");
  const [helpVisibility, setHelpVisibility] = useState<VisibilityEnum>("All Staff");
  const userProgramIds = useSelector(
    (state: RootState) => state.filters.userProgramIds,
  );
  const userClassIds = useSelector((state: RootState) => state.filters.userClassIds);
  const userMentorId = useSelector((state: RootState) => state.filters.userMentorId);

  const { data: users } = useManagementUsersListSuspense({
    ...(userProgramIds.length > 0 ? { program__id__in: userProgramIds } : {}),
    ...(userClassIds.length > 0 ? { classes__id__in: userClassIds } : {}),
    ...(userMentorId ? { mentor__id: userMentorId } : {}),
    clearance__in: [Clearance.Hanich],
  });
  const [myMentees, rest] = _.partition(users, (user) => user.mentor === myId);
  const studentDisplay = [...myMentees, ...rest];

  useEffect(() => {
    if (!user && userId) {
      const userObject = users.find((u) => u.id == userId);
      if (userObject) {
        setUser(userObject);
      }
    }
  }, [user, users, userId]);

  const [errorMessage, setErrorMessage] = useState("");
  return (
    <>
      <Tooltip title="Create new Chat">
        <IconButton
          onClick={() => {
            setModal(true);
          }}
          color="primary"
        >
          <AddCommentIcon />
        </IconButton>
      </Tooltip>
      <ClosableDialog
        open={modal}
        onClose={() => {
          setModal(false);
        }}
        name={
          <Grid container>
            <Grid>Chat with</Grid>
            <Grid size="grow" sx={{ flexGrow: 1, pl: 1 }}>
              <ObjectSelect
                objects={studentDisplay}
                objectToString={(user) => user.display_name}
                value={user}
                setValue={(object) => {
                  setUser(object);
                }}
                name="user"
                label="User"
                customRender={(item) => (
                  <Typography
                    sx={{
                      fontWeight: item.mentor === myId ? "bold" : undefined,
                    }}
                  >
                    {item.display_name}
                  </Typography>
                )}
              />
            </Grid>
          </Grid>
        }
        withDivider={!!user}
        showContent={!!user}
      >
        {user && (
          <>
            <TextField
              label="Title"
              onChange={(e) => {
                setTitle(e.target.value);
              }}
              value={title}
              sx={{ width: "100%", mb: 2 }}
              slotProps={{
                htmlInput: { maxLength: 30 },
              }}
            />
            <FormControl required sx={{ width: "100%" }}>
              <InputLabel>Visibility</InputLabel>
              <Select
                value={helpVisibility}
                label="Visibility"
                onChange={(e) => {
                  setHelpVisibility(e.target.value as VisibilityEnum);
                }}
              >
                {Object.entries(VisibilityEnum).map(([key, value]) => (
                  <MenuItem key={key} value={value}>
                    {value}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            <ChatResponseCreate
              title={title}
              helpType={HelpTypeEnum.Chat}
              helpVisibility={helpVisibility}
              userId={user.id}
              onCreate={() => {
                setModal(false);
              }}
              onCancel={() => {
                setModal(false);
              }}
            />
          </>
        )}
      </ClosableDialog>
      <ErrorPrompt
        message={errorMessage}
        onClose={() => {
          setErrorMessage("");
        }}
      />
    </>
  );
};
