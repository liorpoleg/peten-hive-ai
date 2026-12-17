import Box from "@mui/material/Box";
import Grid from "@mui/material/Grid";
import IconButton from "@mui/material/IconButton";
import Typography from "@mui/material/Typography";
import { ReactNode, useState } from "react";

import {
  useAssignmentsListSuspense,
  useCourseExercisesListSuspense,
} from "src/backend/api/core";
import {
  AssignmentsListParams,
  CourseExercisesListParams,
  CourseUser,
} from "src/backend/api/core.schemas";
import { Boundary } from "src/components/Boundary";
import { ExpandIcon } from "src/components/ExpandIcon";
import { TitleStack } from "src/components/TitleStack";
import { useResettingState } from "src/components/useResettingState";
import { LeftRightOrder } from "src/filters/Order";
import { Matrix, MatrixProps } from "src/routes/course/-components/matrixes/Matrix";

import { MatrixOrder } from "./MatrixOrder";
import { UserOrder, useOrderUsers } from "./orderUsers";
import { MatrixOrientation } from "./orientation";

type ExpandableMatrixBodyProps = {
  users: CourseUser[];
  exerciseParams: CourseExercisesListParams;
  assignmentParams: AssignmentsListParams;
  notOrientable?: boolean;
  userOrder?: UserOrder;
} & Omit<MatrixProps, "users" | "exercises" | "assignments" | "program">;
const ExpandableMatrixBody = ({
  users,
  exerciseParams,
  assignmentParams,
  userOrder = UserOrder.Number,
  ...props
}: ExpandableMatrixBodyProps) => {
  const { data: exercises } = useCourseExercisesListSuspense(exerciseParams, {
    query: { refetchInterval: 10000 },
  });

  const { data: assignments } = useAssignmentsListSuspense(assignmentParams, {
    query: { refetchInterval: 5000 },
  });

  const orderedUsers = useOrderUsers(users, assignments, exercises, userOrder);

  return (
    <Matrix
      exercises={exercises}
      assignments={assignments}
      users={orderedUsers}
      userOrder={userOrder}
      {...props}
    />
  );
};

export type ExpandableMatrixProps = {
  notExpandable?: boolean;
  expandedByDefault?: boolean;
  notOrientable?: boolean;
  sortable?: boolean;
} & Omit<MatrixProps, "users" | "exercises" | "assignments" | "program">;

export const ExpandableMatrix = ({
  notExpandable = false,
  expandedByDefault = false,
  title,
  notOrientable = false,
  sortable = false,
  ...props
}: {
  notExpandable?: boolean;
  expandedByDefault?: boolean;
  title: ReactNode;
  sortable?: boolean;
} & ExpandableMatrixBodyProps) => {
  const [expanded, setExpanded] = useResettingState(expandedByDefault);
  const [orientation, setOrientation] = useState(MatrixOrientation.NORMAL);
  const [userOrder, setUserOrder] = useState<UserOrder>(UserOrder.Number);

  return (
    <>
      <Typography variant="h5" sx={{ mt: 3, textAlign: "left" }}>
        <TitleStack>
          {title}
          {!notExpandable && (
            <IconButton
              onClick={() => {
                setExpanded(!expanded);
              }}
            >
              <ExpandIcon expanded={expanded} />
            </IconButton>
          )}
          {expanded && !notOrientable && (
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
          {expanded && sortable && (
            <MatrixOrder setOrder={setUserOrder} order={userOrder} />
          )}
        </TitleStack>
      </Typography>

      {expanded && (
        <Boundary>
          <ExpandableMatrixBody
            orientation={orientation}
            userOrder={userOrder}
            {...props}
          />
        </Boundary>
      )}
      <Box sx={{ mb: 2 }} />
    </>
  );
};
