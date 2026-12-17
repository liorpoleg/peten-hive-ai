import SchoolIcon from "@mui/icons-material/School";
import Box from "@mui/material/Box";
import Grid from "@mui/material/Grid";
import { useTheme, getLuminance, darken } from "@mui/material/styles";
import TableCell from "@mui/material/TableCell";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { ReactNode } from "react";

import { CourseUser, Exercise, StatusEnum } from "src/backend/api/core.schemas";
import { ListItemButton } from "src/components/Links";
import { formatTime } from "src/routes/course/-components/assignments/utils";
import { ExerciseTitle } from "src/routes/course/-components/exercises/ExerciseTitle";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

import { MatrixOrientation } from "./orientation";

const enum CellOrientation {
  TOP = 0,
  SIDE = 1,
}

const TitleCell = ({
  children,
  orientation,
  color,
  isFirst = false,
  border = false,
  multipleWidth = 1,
}: {
  children: ReactNode;
  orientation: CellOrientation;
  color: string;
  isFirst?: boolean;
  border?: boolean;
  multipleWidth?: number;
}) => {
  const theme = useTheme();

  return (
    <TableCell
      component="th"
      scope="row"
      dir="auto"
      sx={{
        width: theme.matrixSize * multipleWidth,
        minWidth: theme.matrixSize * multipleWidth,
        maxWidth: theme.matrixSize * multipleWidth,
        position: orientation == CellOrientation.SIDE ? "sticky" : "initial",
        left: 0,
        height: "auto",
        background: color,
        textAlign: "center",
        borderBottom: "none",
        p: 0,
        zIndex: 3,
        ...(orientation == CellOrientation.TOP
          ? {
              ...(border ? { borderLeft: "1px solid #121212" } : {}),
              "&:last-child": {
                borderRadius: (theme) => `0 ${theme.shape.borderRadius}px 0 0`,
              },
            }
          : {}),
        ...(isFirst
          ? {
              "&:first-of-type": {
                borderRadius: (theme) => `${theme.shape.borderRadius}px 0 0 0`,
                borderLeft: "none",
              },
              "&:first-of-type:last-child": {
                borderRadius: (theme) =>
                  `${theme.shape.borderRadius}px ${theme.shape.borderRadius}px 0 0`,
              },
            }
          : {}),
      }}
    >
      {children}
    </TableCell>
  );
};

export const ExerciseCell = ({
  orientation,
  exercise,
  hideUser = false,
  hideSubject = false,
  hideModule = false,
  average,
}: {
  orientation: MatrixOrientation;
  exercise: Exercise;
  hideUser?: boolean;
  hideSubject?: boolean;
  hideModule?: boolean;
  average?: number;
}) => {
  const theme = useTheme();
  const { isSegel } = useImmutableUserData();
  const isNormal = orientation == MatrixOrientation.NORMAL;
  const color =
    getLuminance(exercise.parent_subject_color) > 0.5 ? "black" : "white";
  return (
    <TitleCell
      orientation={isNormal ? CellOrientation.TOP : CellOrientation.SIDE}
      color={exercise.parent_subject_color}
      isFirst={hideUser && isNormal}
      border
      multipleWidth={!isNormal ? 1.5 : 1}
    >
      <Grid
        container
        direction={isNormal ? "column" : "row"}
        sx={{ alignItems: "stretch", width: "100%" }}
      >
        <Grid size={!isNormal && isSegel ? 9 : 12}>
          <Box sx={{ display: "flex", flexDirection: "column", height: "100%" }}>
            <ExerciseTitle
              exercise={exercise}
              hideSubject={hideSubject}
              hideModule={hideModule}
              size={theme.matrixSize}
            />
          </Box>
        </Grid>
        {isSegel && (
          <Grid
            size={!isNormal ? 3 : 12}
            sx={{
              backgroundColor: theme.palette.action.disabled,
              color,
              alignItems: "center",
            }}
            container
          >
            <Grid size="grow">
              <Tooltip title="Average work time">
                <Typography
                  sx={{
                    textAlign: "center",
                    fontSize: "1em",
                  }}
                  noWrap
                >
                  {formatTime(average ?? 0)}
                </Typography>
              </Tooltip>
            </Grid>
          </Grid>
        )}
      </Grid>
    </TitleCell>
  );
};

const StudentCellBody = ({
  user,
  total,
  children,
  orientation,
}: {
  user: CourseUser;
  total?: number;
  children?: ReactNode;
  orientation: MatrixOrientation;
}) => {
  const { isSegel } = useImmutableUserData();
  const isNormal = orientation == MatrixOrientation.NORMAL;
  const width = isNormal ? undefined : "100%";
  return (
    <Grid
      container
      direction={orientation == MatrixOrientation.NORMAL ? "row" : "column"}
      sx={{ alignItems: "center", width: "100%" }}
    >
      <Grid size={isSegel ? 2 : 12} sx={{ width }}>
        {user.teacher ? (
          <Tooltip title="Teacher">
            <SchoolIcon />
          </Tooltip>
        ) : (
          <Typography sx={{ textAlign: "center", fontSize: "1em", width }} noWrap>
            {
              // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
              user.number!
            }
          </Typography>
        )}
      </Grid>
      {children && (
        <Grid size={7} sx={{ width }}>
          {children}
        </Grid>
      )}
      {isSegel && (
        <Grid size={3} sx={{ width, textAlign: "center" }}>
          <Tooltip title="Total work time">
            <Typography
              sx={{
                fontSize: "1em",
                opacity: 0.5,
                width,
                textAlign: "center",
              }}
            >
              {formatTime(total ?? 0)}
            </Typography>
          </Tooltip>
        </Grid>
      )}
    </Grid>
  );
};

export const StudentCell = ({
  orientation,
  user,
  total,
}: {
  orientation: MatrixOrientation;
  user: CourseUser;
  total?: number;
}) => {
  const { isSegel } = useImmutableUserData();
  const theme = useTheme();
  const hasOverride = user.override_queue != null;
  const presentStatuses: StatusEnum[] = [
    StatusEnum.Present,
    StatusEnum.Raised_Hand,
    StatusEnum.Toilet_Request,
  ];
  const isAway = !presentStatuses.includes(user.status);
  const hasChoices = user.current_assignment_options.length > 1;
  const tooltipTitle = `This student is ${isAway ? "away" : "present"}${hasOverride ? " & in override mode" : ""}${hasChoices ? ", using a choose queue" : ""}`;
  return (
    <TitleCell
      orientation={
        orientation == MatrixOrientation.NORMAL
          ? CellOrientation.SIDE
          : CellOrientation.TOP
      }
      color={darken(
        isSegel && hasOverride ? theme.palette.error.main : "#5a5a5a",
        isSegel && isAway ? 0.2 : 0,
      )}
      multipleWidth={orientation == MatrixOrientation.NORMAL && isSegel ? 1.5 : 1}
    >
      {isSegel ? (
        <Tooltip title={tooltipTitle}>
          <ListItemButton
            to="/mentor/students"
            search={{ id: user.id }}
            color={theme.palette.grey[100]}
            sx={{
              px: 0,
              py: "10px",
              color: hasChoices ? theme.palette.info.main : undefined,
            }}
          >
            <StudentCellBody user={user} total={total} orientation={orientation}>
              <Typography sx={{ textAlign: "center", fontSize: "1em" }} noWrap>
                {orientation == MatrixOrientation.NORMAL
                  ? user.first_name
                  : // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
                    `${user.first_name!} ${user.last_name!}`}
              </Typography>
              {orientation == MatrixOrientation.NORMAL && (
                <Typography sx={{ textAlign: "center", fontSize: "1em" }} noWrap>
                  {user.last_name}
                </Typography>
              )}
            </StudentCellBody>
          </ListItemButton>
        </Tooltip>
      ) : (
        <StudentCellBody user={user} total={total} orientation={orientation} />
      )}
    </TitleCell>
  );
};
