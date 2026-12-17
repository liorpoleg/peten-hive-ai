import Grid from "@mui/material/Grid";
import { useTheme } from "@mui/material/styles";

import { CourseUser, Subject } from "src/backend/api/core.schemas";
import { Link } from "src/components/Links";
import {
  ExpandableMatrix,
  ExpandableMatrixProps,
} from "src/routes/course/-components/matrixes/ExpandableMatrix";

export const UserMatrix = ({
  user,
  subject,
  ...props
}: {
  user: CourseUser;
  subject: Subject;
} & ExpandableMatrixProps) => {
  const theme = useTheme();
  return (
    <Grid size={12}>
      <ExpandableMatrix
        title={
          <Link
            to="/course/$subject"
            params={{ subject: subject.id }}
            color={theme.palette.grey[100]}
            sx={{
              textDecoration: "none",
              "&:hover": {
                textDecoration: "underline",
              },
            }}
          >
            {subject.symbol}. {subject.name}
          </Link>
        }
        users={[user]}
        exerciseParams={{ parent_module__parent_subject__id: subject.id }}
        assignmentParams={{
          user__id__in: [user.id],
          exercise__parent_module__parent_subject__id: subject.id,
        }}
        hideUser
        hideSubject
        {...props}
      />
    </Grid>
  );
};
