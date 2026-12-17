import Groups2Icon from "@mui/icons-material/Groups2";
import MenuBookIcon from "@mui/icons-material/MenuBook";
import TuneIcon from "@mui/icons-material/Tune";
import Badge from "@mui/material/Badge";
import Box from "@mui/material/Box";
import { grey } from "@mui/material/colors";
import Grid from "@mui/material/Grid";
import { ReactNode } from "react";
import { useDispatch, useSelector } from "react-redux";

import {
  useCourseProgramsListSuspense,
  useManagementClassesListSuspense,
} from "src/backend/api/core";
import { AssignmentStatusEnum } from "src/backend/api/core.schemas";
import { ObjectSelect } from "src/components/ObjectSelect";
import { ClassSelect } from "src/filters/ClassFilter";
import { MentorFilter } from "src/filters/MentorFilter";
import { TextFilter } from "src/filters/TextFilter";
import { AssignmentStatusIcon } from "src/routes/course/-components/assignments/AssignmentStatusIcon";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { RootState } from "src/store";
import {
  setUserClasses,
  setUserMentor,
  setUserPrograms,
  setAssignmentStatuses,
  setObjectPrograms,
} from "src/store/slices/filters";

import { AppBarMenu } from "./Menu";

const FilterIcon = ({ icon, name }: { icon: ReactNode; name: ReactNode }) => (
  <Grid
    container
    direction="column"
    alignItems="center"
    justifyContent="center"
    sx={{ color: grey[400] }}
    size="auto"
  >
    <Grid>{icon}</Grid>
    <Grid sx={{ mt: -1, minWidth: "3.5em", textAlign: "center" }}>{name}</Grid>
  </Grid>
);

const useFiltering = () => {
  const currentFilters = useSelector((state: RootState) => state.filters);
  return (
    currentFilters.objectPrograms.length > 0 ||
    currentFilters.userPrograms.length > 0 ||
    currentFilters.userClasses.length > 0 ||
    currentFilters.userMentor
  );
};

const StaffFilters = () => {
  const dispatch = useDispatch();
  const currentFilters = useSelector((state: RootState) => state.filters);

  const { data: classes } = useManagementClassesListSuspense();

  return (
    <>
      <Grid size="grow">
        <MentorFilter
          value={currentFilters.userMentor}
          label="Filter students by mentor"
          setValue={(object) => {
            dispatch(setUserMentor(object));
          }}
        />
      </Grid>
      <Grid size={12}>
        <ClassSelect
          objects={classes.filter(
            (c) =>
              currentFilters.userPrograms.length == 0 ||
              currentFilters.userPrograms.map((p) => p.id).includes(c.program),
          )}
          value={currentFilters.userClasses}
          setValue={(object) => {
            dispatch(setUserClasses(object));
          }}
          name="userClasses"
          label="Filter students by class"
          multiple
        />
      </Grid>
    </>
  );
};
export const Filters = () => {
  const { isSegel } = useImmutableUserData();

  const dispatch = useDispatch();
  const currentFilters = useSelector((state: RootState) => state.filters);

  const { data: programs } = useCourseProgramsListSuspense();

  const filtering = useFiltering();

  return (
    <AppBarMenu
      title="Filters"
      icon={
        <Badge variant="dot" color="secondary" badgeContent={filtering ? 1 : 0}>
          <TuneIcon />
        </Badge>
      }
      popover
    >
      {() => (
        <Grid
          container
          rowSpacing={2}
          sx={{ width: "50vw", minWidth: "50em", p: 1, py: 2 }}
        >
          <Grid size={12} container spacing={1}>
            <FilterIcon icon={<MenuBookIcon />} name="Objects" />
            <Grid container size="grow" spacing={1}>
              <Grid size={12}>
                <ObjectSelect
                  objects={programs}
                  objectToString={(program) => program.name}
                  value={currentFilters.objectPrograms}
                  setValue={(object) => {
                    dispatch(setObjectPrograms(object));
                  }}
                  name="objectProgram"
                  label="Filter subjects bar by program"
                  multiple
                />
              </Grid>
              <Grid size={12}>
                <TextFilter
                  hideTagName
                  options={Object.values(AssignmentStatusEnum)}
                  text={currentFilters.assignmentStatuses}
                  setText={(object) => {
                    dispatch(setAssignmentStatuses(object));
                  }}
                  label="Highlight Matrix Statuses"
                  name="status"
                  iconRender={(option) => (
                    <Box sx={{ display: "flex" }}>
                      <AssignmentStatusIcon status={option} />
                    </Box>
                  )}
                  customRender={(option) => (
                    <>
                      <AssignmentStatusIcon status={option} />
                      <Box sx={{ pl: 1 }}>{option}</Box>
                    </>
                  )}
                />
              </Grid>
            </Grid>
          </Grid>

          <Grid
            size={12}
            sx={{
              borderBottomWidth: 1,
              borderBottomColor: grey[700],
              borderBottomStyle: "dashed",
            }}
          />

          <Grid container size={12} spacing={1}>
            <FilterIcon icon={<Groups2Icon />} name="Users" />
            <Grid container size="grow" spacing={1}>
              <Grid size="grow">
                <ObjectSelect
                  objects={programs}
                  objectToString={(program) => program.name}
                  value={currentFilters.userPrograms}
                  setValue={(object) => {
                    dispatch(setUserPrograms(object));
                    const ids = object.map((p) => p.id);
                    dispatch(
                      setUserClasses(
                        ids.length > 0
                          ? currentFilters.userClasses.filter((c) =>
                              ids.includes(c.program),
                            )
                          : currentFilters.userClasses,
                      ),
                    );
                  }}
                  name="userProgram"
                  label="Filter students by program"
                  multiple
                />
              </Grid>
              {isSegel && <StaffFilters />}
            </Grid>
          </Grid>
        </Grid>
      )}
    </AppBarMenu>
  );
};
