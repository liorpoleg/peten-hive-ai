import Grid from "@mui/material/Grid";
import { useSelector } from "react-redux";

import { HelpStatusEnum, HelpTypeEnum } from "src/backend/api/core.schemas";
import { useResettingState } from "src/components/useResettingState";
import { MentorIdFilter } from "src/filters/MentorFilter";
import { ToggleFilter } from "src/filters/ToggleFilter";
import { UserIdFilter } from "src/filters/UserFilter";
import {
  BaseHelpList,
  BaseHelpListProps,
} from "src/routes/(help)/-components/BaseHelpList";
import { HelpStatusFilter } from "src/routes/(help)/-components/HelpStatusFilter";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { RootState } from "src/store";

import { CreateChat } from "./CreateChat";

const openStatusOnly: HelpStatusEnum[] = ["Open"];

const HanichChatList = ({
  status = openStatusOnly,
  expandedByDefault = true,
  alwaysExpanded = true,
  ...props
}: BaseHelpListProps & { status?: HelpStatusEnum[] }) => {
  const [filterStatus, setFilterStatus] = useResettingState(status);

  return (
    <BaseHelpList
      name="Chats"
      {...props}
      expandedByDefault={expandedByDefault}
      alwaysExpanded={alwaysExpanded}
      extraParams={{ status: filterStatus, type: [HelpTypeEnum.Chat] }}
      extraButtons={
        <Grid sx={{ ml: 1 }}>
          <HelpStatusFilter value={filterStatus} setValue={setFilterStatus} />
        </Grid>
      }
    />
  );
};

const CheckerChatList = ({
  user = null,
  status = openStatusOnly,
  expandedByDefault = true,
  alwaysExpanded = true,
  ...props
}: BaseHelpListProps & {
  user?: number[] | null;
  status?: HelpStatusEnum[];
}) => {
  const [filterUser, setFilterUser] = useResettingState<number[] | null>(user);
  const [filterStatus, setFilterStatus] = useResettingState(status);

  return (
    <BaseHelpList
      name="Chats"
      {...props}
      expandedByDefault={expandedByDefault}
      alwaysExpanded={alwaysExpanded}
      extraParams={{
        user: filterUser,
        status: filterStatus,
        type: [HelpTypeEnum.Chat],
      }}
      extraFilters={
        <>
          <Grid size={6}>
            <UserIdFilter value={filterUser} setValue={setFilterUser} />
          </Grid>
          <Grid size={6}>
            <HelpStatusFilter value={filterStatus} setValue={setFilterStatus} />
          </Grid>
        </>
      }
    />
  );
};

const SegelChatList = ({
  user = null,
  status = openStatusOnly,
  mentor = null,
  created = false,
  expandedByDefault = true,
  alwaysExpanded = true,
  ...props
}: BaseHelpListProps & {
  user?: number[] | null;
  status?: HelpStatusEnum[];
  mentor?: number[] | null;
  created?: boolean;
}) => {
  const { id } = useImmutableUserData();

  const [filterUser, setFilterUser] = useResettingState<number[] | null>(user);
  const [filterStatus, setFilterStatus] = useResettingState(status);

  const [filterCreatedBy, setFilterCreatedBy] = useResettingState(created);
  const userMentorId = useSelector((state: RootState) => state.filters.userMentorId);
  const [filterMentor, setFilterMentor] = useResettingState(
    mentor ?? (userMentorId ? [userMentorId] : null),
  );
  return (
    <BaseHelpList
      name="Chats"
      {...props}
      expandedByDefault={expandedByDefault}
      alwaysExpanded={alwaysExpanded}
      extraParams={{
        user: filterUser,
        status: filterStatus,
        type: [HelpTypeEnum.Chat],
        created_by: filterCreatedBy ? id : undefined,
        mentor: filterMentor,
      }}
      extraButtons={
        <Grid sx={{ ml: 1 }}>
          <CreateChat />
        </Grid>
      }
      extraFilters={
        <>
          <Grid size={{ xs: 6, xl: 3.75 }}>
            <UserIdFilter value={filterUser} setValue={setFilterUser} />
          </Grid>
          <Grid size={{ xs: 6, xl: 3.75 }}>
            <MentorIdFilter value={filterMentor} setValue={setFilterMentor} />
          </Grid>
          <Grid size={{ xs: 6, xl: 3 }}>
            <HelpStatusFilter value={filterStatus} setValue={setFilterStatus} />
          </Grid>
          <Grid size={{ xs: 6, xl: 1.5 }}>
            <ToggleFilter
              value={filterCreatedBy}
              setValue={setFilterCreatedBy}
              title="Created By Me"
            />
          </Grid>
        </>
      }
    />
  );
};

export const ChatList = ({
  user = null,
  status = openStatusOnly,
  mentor = null,
  created = false,
  ...props
}: BaseHelpListProps & {
  user?: number[] | null;
  status?: HelpStatusEnum[];
  mentor?: number[] | null;
  created?: boolean;
}) => {
  const { isSegel, isChecker, isHanich } = useImmutableUserData();

  if (isSegel) {
    return (
      <SegelChatList
        {...props}
        user={user}
        status={status}
        mentor={mentor}
        created={created}
      />
    );
  }
  if (isChecker) {
    return <CheckerChatList {...props} user={user} status={status} />;
  }
  if (isHanich) {
    return <HanichChatList {...props} status={status} />;
  }
};
