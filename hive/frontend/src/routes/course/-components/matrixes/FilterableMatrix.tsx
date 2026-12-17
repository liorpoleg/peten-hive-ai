import Grid from "@mui/material/Grid";
import Typography from "@mui/material/Typography";
import { ReactNode, useMemo, useState } from "react";
import { useSelector } from "react-redux";

import {
  useAssignmentsListSuspense,
  useCourseExercisesListSuspense,
  useManagementUsersListSuspense,
} from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { Boundary } from "src/components/Boundary";
import { CollapsibleFilter } from "src/components/CollapsibleFilter";
import { useResettingState } from "src/components/useResettingState";
import { ClassIdFilter } from "src/filters/ClassFilter";
import { MentorIdFilter } from "src/filters/MentorFilter";
import { LeftRightOrder } from "src/filters/Order";
import { TagIdFilter } from "src/filters/TagFilter";
import { ToggleFilter } from "src/filters/ToggleFilter";
import { UserIdFilter } from "src/filters/UserFilter";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { RootState } from "src/store";

import { Matrix, MatrixProps } from "./Matrix";
import { MatrixOrder } from "./MatrixOrder";
import { UserOrder, useOrderUsers } from "./orderUsers";
import { MatrixOrientation } from "./orientation";
type FilteredMatrixProps = Partial<
  Omit<MatrixProps, "exercises" | "assignments" | "program" | "users">
>;
type FilterProps = FilteredMatrixProps & {
  exerciseId?: number;
  subjectId?: number;
  moduleId?: number;
  queueId?: number;
  userIds?: number[];
};
export type FilterableMatrixProps = Omit<FilterProps, "orientation"> & {
  title?: ReactNode;
  alwaysExpanded?: boolean;
  expandedByDefault?: boolean;
  setExpanded?: (isContentCollapsed: boolean) => void;
  notOrientable?: boolean;
  initialOrientation?: MatrixOrientation;
};

const filterClassesDefault: number[] = [];

const FilterableMatrixBody = ({
  exerciseId,
  subjectId,
  moduleId,
  queueId,
  userOrder,
  hideEmpty,
  filterMentor = undefined,
  filterClasses = filterClassesDefault,
  filterUsers,
  filterTags,
  ...props
}: {
  exerciseId?: number;
  userOrder: UserOrder;
  filterMentor?: number[] | null;
  filterClasses?: number[];
  filterUsers: number[];
  filterTags: number[];
  hideEmpty: boolean;
} & FilterProps) => {
  const userProgramIds = useSelector(
    (state: RootState) => state.filters.userProgramIds,
  );

  if (exerciseId && filterTags.length > 0) {
    throw new Error("Exercise ID and filter tags cannot be used together");
  }

  const { data: assignments } = useAssignmentsListSuspense(
    {
      ...(exerciseId ? { exercise__id: exerciseId } : {}),
      ...(queueId ? { queue__id: queueId } : {}),
      ...(subjectId
        ? { exercise__parent_module__parent_subject__id: subjectId }
        : {}),
      ...(moduleId ? { exercise__parent_module__id: moduleId } : {}),
      ...(filterMentor ? { user__mentor__id__in: filterMentor } : {}),
      ...(filterTags.length > 0 ? { exercise__tags__id__in: filterTags } : {}),
      ...(filterClasses.length > 0 ? { user__classes__id__in: filterClasses } : {}),
      ...(filterUsers.length > 0 ? { user__id__in: filterUsers } : {}),
      ...(userProgramIds.length > 0
        ? { user__program__id__in: userProgramIds }
        : {}),
    },
    {
      query: { refetchInterval: 10000 },
    },
  );

  const { data: exercises } = useCourseExercisesListSuspense(
    {
      ...(exerciseId ? { id: exerciseId } : {}),
      ...(queueId ? { queue__id: queueId } : {}),
      ...(subjectId ? { parent_module__parent_subject__id: subjectId } : {}),
      ...(moduleId ? { parent_module__id: moduleId } : {}),
      ...(filterTags.length > 0 ? { tags__id__in: filterTags } : {}),
    },
    {
      query: { refetchInterval: 10000 },
    },
  );

  const { data: users } = useManagementUsersListSuspense(
    {
      ...(userProgramIds.length > 0 ? { program__id__in: userProgramIds } : {}),
      ...(filterMentor ? { mentor__id__in: filterMentor } : {}),
      ...(filterClasses.length > 0 ? { classes__id__in: filterClasses } : {}),
      clearance__in: [Clearance.Hanich],
      ...(filterUsers.length > 0 ? { id__in: filterUsers } : {}),
    },
    {
      query: {
        refetchInterval: 10000,
      },
    },
  );

  const orderedUsers = useOrderUsers(users, assignments, exercises, userOrder);

  const shownUsers = useMemo(
    () =>
      hideEmpty
        ? orderedUsers.filter((user) =>
            assignments.find((assignment) => assignment.user === user.id),
          )
        : orderedUsers,
    [orderedUsers, assignments, hideEmpty],
  );

  if (shownUsers.length == 0 || exercises.length == 0) {
    return (
      <Typography variant="caption" sx={{ opacity: 0.5 }}>
        No matching rows found
      </Typography>
    );
  }
  return (
    <Matrix
      users={shownUsers}
      exercises={exercises}
      assignments={assignments}
      userOrder={userOrder}
      {...props}
    />
  );
};

const BaseFilterableMatrix = ({
  title,
  notOrientable = false,
  alwaysExpanded = false,
  expandedByDefault = false,
  extraFilters,
  filterClasses,
  filterMentor,
  exerciseId,
  ...props
}: {
  extraFilters?: ReactNode;
  filterClasses?: number[];
  filterMentor?: number[] | null;
} & FilterableMatrixProps) => {
  const [userOrder, setUserOrder] = useState<UserOrder>(UserOrder.Number);
  const [filterTags, setFilterTags] = useState<number[]>([]);
  const [filterUsers, setFilterUsers] = useState<number[]>([]);
  const [hideEmpty, setHideEmpty] = useState(true);
  const [orientation, setOrientation] = useState(MatrixOrientation.NORMAL);
  const [expanded, setExpanded] = useState(expandedByDefault || alwaysExpanded);

  const [isFiltering, setIsFiltering] = useState(false);

  return (
    <>
      <CollapsibleFilter
        title={title}
        filtersExpanded={isFiltering}
        setFiltersExpanded={setIsFiltering}
        setIsContentExpanded={alwaysExpanded ? undefined : setExpanded}
        isContentExpanded={expanded}
        extraButtons={
          <>
            <Grid sx={{ ml: 0.5 }}>
              <MatrixOrder setOrder={setUserOrder} order={userOrder} />
            </Grid>
            {!notOrientable && (
              <Grid sx={{ ml: 0.5 }}>
                <LeftRightOrder
                  setOrder={setOrientation}
                  order={orientation}
                  upValue={MatrixOrientation.NORMAL}
                  downValue={MatrixOrientation.REVERSED}
                  title="Change Matrix Orientation"
                />
              </Grid>
            )}
          </>
        }
      >
        <Boundary>
          {extraFilters}

          <Grid size={exerciseId ? "grow" : { xs: 12, lg: 6 }}>
            <UserIdFilter value={filterUsers} setValue={setFilterUsers} />
          </Grid>

          {!exerciseId && (
            <>
              <Grid size="grow">
                <TagIdFilter value={filterTags} setValue={setFilterTags} />
              </Grid>

              <Grid size="auto">
                <ToggleFilter
                  value={hideEmpty}
                  setValue={setHideEmpty}
                  title="Hide Empty"
                />
              </Grid>
            </>
          )}
        </Boundary>
      </CollapsibleFilter>
      {expanded && (
        <Boundary>
          <FilterableMatrixBody
            userOrder={userOrder}
            filterTags={exerciseId ? [] : filterTags}
            hideEmpty={exerciseId ? true : hideEmpty}
            orientation={exerciseId ? MatrixOrientation.REVERSED : orientation}
            filterClasses={filterClasses}
            filterMentor={filterMentor}
            filterUsers={filterUsers}
            exerciseId={exerciseId}
            {...props}
          />
        </Boundary>
      )}
    </>
  );
};

const SegelFilterableMatrix = ({ ...props }: FilterableMatrixProps) => {
  const userClassIds = useSelector((state: RootState) => state.filters.userClassIds);

  const [filterClasses, setFilterClasses] =
    useResettingState<number[]>(userClassIds);

  const userMentorId = useSelector((state: RootState) => state.filters.userMentorId);
  const [filterMentor, setFilterMentor] = useResettingState(
    userMentorId ? [userMentorId] : null,
  );

  return (
    <BaseFilterableMatrix
      filterClasses={filterClasses}
      filterMentor={filterMentor}
      {...props}
      extraFilters={
        <>
          <Grid size={{ xs: 12, lg: 6 }}>
            <ClassIdFilter value={filterClasses} setValue={setFilterClasses} />
          </Grid>
          <Grid size={{ xs: 12, lg: 6 }}>
            <MentorIdFilter value={filterMentor} setValue={setFilterMentor} />
          </Grid>
        </>
      }
    />
  );
};

export const FilterableMatrix = ({ ...props }: FilterableMatrixProps) => {
  const { isSegel } = useImmutableUserData();

  if (isSegel) return <SegelFilterableMatrix {...props} />;
  return <BaseFilterableMatrix {...props} />;
};
