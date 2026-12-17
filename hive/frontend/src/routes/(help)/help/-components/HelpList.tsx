import Grid from "@mui/material/Grid";
import TextField from "@mui/material/TextField";
import { useState } from "react";
import { useSelector } from "react-redux";

import { HelpStatusEnum, HelpTypeEnum } from "src/backend/api/core.schemas";
import { useResettingState } from "src/components/useResettingState";
import { ClassIdFilter } from "src/filters/ClassFilter";
import { CourseObject, CourseObjectFilter } from "src/filters/CourseObjectFilter";
import { MentorIdFilter } from "src/filters/MentorFilter";
import { TextFilter } from "src/filters/TextFilter";
import { ToggleFilter } from "src/filters/ToggleFilter";
import { UserIdFilter } from "src/filters/UserFilter";
import {
  BaseHelpList,
  BaseHelpListProps,
} from "src/routes/(help)/-components/BaseHelpList";
import { HelpStatusFilter } from "src/routes/(help)/-components/HelpStatusFilter";
import { helpTypeNames } from "src/routes/(help)/-components/utils";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { RootState } from "src/store";

import { HelpRequest } from "./HelpRequest";

const openStatusOnly: HelpStatusEnum[] = ["Open"];

const HanichHelpList = ({
  exercise = null,
  status = openStatusOnly,
  lecture = false,
  ...props
}: BaseHelpListProps & {
  exercise?: number | null;
  status?: HelpStatusEnum[];
  lecture?: boolean;
}) => {
  const [filterStatus, setFilterStatus] = useResettingState(status);

  return (
    <BaseHelpList
      name="Helps"
      {...props}
      extraParams={{
        status: filterStatus,
        exercise,
        type: exercise
          ? [HelpTypeEnum.Exercise]
          : [
              HelpTypeEnum.Error,
              HelpTypeEnum.Exercise,
              HelpTypeEnum.Medical,
              HelpTypeEnum.Music,
              HelpTypeEnum.Other,
              HelpTypeEnum.Request,
            ],
      }}
      extraButtons={
        <>
          <Grid sx={{ ml: 1, minWidth: 200 }}>
            <HelpStatusFilter setValue={setFilterStatus} value={filterStatus} />
          </Grid>
          <Grid sx={{ ml: 1 }}>
            <HelpRequest exercise={exercise} lecture={lecture} />
          </Grid>
        </>
      }
    />
  );
};

const CheckerHelpList = ({
  exercise = null,
  status = openStatusOnly,
  module = null,
  subject = null,
  user = null,
  ...props
}: BaseHelpListProps & {
  exercise?: number | null;
  module?: number | null;
  subject?: number | null;
  status?: HelpStatusEnum[];
  user?: number[] | null;
}) => {
  const [filterStatus, setFilterStatus] = useResettingState(status);

  const [filterCourseObject, setFilterCourseObject] =
    useResettingState<CourseObject | null>({
      subject,
      module,
      exercise,
      name: "",
    });

  const [filterUser, setFilterUser] = useResettingState<number[] | null>(user);

  return (
    <BaseHelpList
      name="Helps"
      {...props}
      extraParams={{
        exercise: filterCourseObject ? filterCourseObject.exercise : null,
        module: filterCourseObject ? filterCourseObject.module : null,
        subject: filterCourseObject ? filterCourseObject.subject : null,
        status: filterStatus,
        user: filterUser,
      }}
      extraFilters={
        <>
          <Grid size={{ xs: 6, lg: 4 }}>
            <HelpStatusFilter setValue={setFilterStatus} value={filterStatus} />
          </Grid>
          <Grid size={{ xs: 6, lg: 2 }}>
            <UserIdFilter value={filterUser} setValue={setFilterUser} />
          </Grid>
          <Grid size={{ xs: 12, lg: 6 }}>
            <CourseObjectFilter
              value={filterCourseObject}
              setValue={setFilterCourseObject}
            />
          </Grid>
        </>
      }
    />
  );
};

const helpTypeDefault: HelpTypeEnum[] = [
  "Error",
  "Exercise",
  "Medical",
  "Music",
  "Other",
  "Request",
];

const SegelHelpList = ({
  classroom = null,
  user = null,
  exercise = null,
  module = null,
  subject = null,
  current = false,
  mentor = null,
  status = openStatusOnly,
  type = helpTypeDefault,
  small = false,
  ...props
}: BaseHelpListProps & {
  classroom?: number | null;
  user?: number[] | null;
  exercise?: number | null;
  module?: number | null;
  subject?: number | null;
  status?: HelpStatusEnum[];
  type?: HelpTypeEnum[];
  current?: boolean;
  mentor?: number[] | null;
  small?: boolean;
}) => {
  const [filterCourseObject, setFilterCourseObject] =
    useResettingState<CourseObject | null>({
      subject,
      module,
      exercise,
      name: "",
    });
  const [filterType, setFilterType] = useResettingState(type);
  const [freeText, setFreeText] = useState("");

  const userClassIds = useSelector((state: RootState) => state.filters.userClassIds);

  const [filterClasses, setFilterClasses] = useResettingState<number[]>(
    classroom ? [classroom] : userClassIds,
  );

  const [filterUser, setFilterUser] = useResettingState<number[] | null>(user);
  const [filterStatus, setFilterStatus] = useResettingState(status);

  const [filterCurrent, setFilterCurrent] = useResettingState(current);

  const userMentorId = useSelector((state: RootState) => state.filters.userMentorId);
  const [filterMentor, setFilterMentor] = useResettingState(
    mentor ?? (userMentorId ? [userMentorId] : null),
  );

  return (
    <BaseHelpList
      name="Helps"
      {...props}
      extraParams={{
        classrooms: filterClasses,
        user: filterUser,
        exercise: filterCourseObject ? filterCourseObject.exercise : null,
        module: filterCourseObject ? filterCourseObject.module : null,
        subject: filterCourseObject ? filterCourseObject.subject : null,
        status: filterStatus,
        type: filterType,
        current: filterCurrent,
        mentor: filterMentor,
        free_text: freeText,
      }}
      extraFilters={
        <>
          <Grid size={{ xs: 12, md: 6 }}>
            <CourseObjectFilter
              value={filterCourseObject}
              setValue={setFilterCourseObject}
            />
          </Grid>
          <Grid size={{ xs: 12, md: 6 }}>
            <ClassIdFilter value={filterClasses} setValue={setFilterClasses} />
          </Grid>
          <Grid size={{ xs: 6 }}>
            <UserIdFilter value={filterUser} setValue={setFilterUser} />
          </Grid>
          <Grid size={{ xs: 6 }}>
            <MentorIdFilter value={filterMentor} setValue={setFilterMentor} />
          </Grid>
          <Grid size={12}>
            <TextField
              label="Text Search"
              name="text_search"
              onChange={(e) => {
                setFreeText(e.target.value);
              }}
              value={freeText}
              fullWidth
            />
          </Grid>
          <Grid size={{ xs: 12, xl: small ? undefined : 5.5 }}>
            <TextFilter
              setText={setFilterType}
              text={filterType}
              options={helpTypeNames}
              label="Type"
              name="type"
              objectToString={(type) =>
                type.name == HelpTypeEnum.Exercise ? "Exercise / Lecture" : type.name
              }
            />
          </Grid>
          <Grid
            size={{
              xs: 12,
              sm: small ? undefined : "grow",
            }}
          >
            <HelpStatusFilter setValue={setFilterStatus} value={filterStatus} />
          </Grid>
          <Grid
            size={{
              xs: 12,
              md: small ? undefined : "auto",
            }}
          >
            <ToggleFilter
              value={filterCurrent}
              setValue={setFilterCurrent}
              title="Current Assignment"
            />
          </Grid>
        </>
      }
    />
  );
};

export const HelpList = ({
  classroom = null,
  user = null,
  exercise = null,
  module = null,
  subject = null,
  current = false,
  mentor = null,
  status = openStatusOnly,
  type = helpTypeNames,
  small = false,
  lecture = false,
  ...props
}: BaseHelpListProps & {
  classroom?: number | null;
  user?: number[] | null;
  exercise?: number | null;
  module?: number | null;
  subject?: number | null;
  status?: HelpStatusEnum[];
  type?: HelpTypeEnum[];
  current?: boolean;
  mentor?: number[] | null;
  small?: boolean;
  lecture?: boolean;
}) => {
  const { isSegel, isChecker, isHanich } = useImmutableUserData();

  if (isSegel) {
    return (
      <SegelHelpList
        {...props}
        classroom={classroom}
        user={user}
        exercise={exercise}
        module={module}
        subject={subject}
        current={current}
        mentor={mentor}
        status={status}
        type={type}
        small={small}
      />
    );
  }

  if (isChecker) {
    return (
      <CheckerHelpList
        {...props}
        exercise={exercise}
        module={module}
        subject={subject}
        status={status}
        user={user}
      />
    );
  }

  if (isHanich) {
    return (
      <HanichHelpList
        {...props}
        exercise={exercise}
        status={status}
        lecture={lecture}
      />
    );
  }
};
