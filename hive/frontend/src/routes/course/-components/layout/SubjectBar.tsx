import AppBar from "@mui/material/AppBar";
import Box from "@mui/material/Box";
import { useTheme } from "@mui/material/styles";
import Tabs from "@mui/material/Tabs";
import Toolbar from "@mui/material/Toolbar";
import Tooltip from "@mui/material/Tooltip";
import { useNavigate, useRouterState } from "@tanstack/react-router";
import { matchSorter } from "match-sorter";
import { useEffect, ReactNode, useState } from "react";
import { useSelector } from "react-redux";

import {
  useCourseProgramsListSuspense,
  useCourseSubjectsListSuspense,
} from "src/backend/api/core";
import { Subject } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { SubjectCreate } from "src/backend/forms/Subject";
import { Boundary } from "src/components/Boundary";
import { Tab } from "src/components/Links";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { RootState } from "src/store";

import { HamburgerMenu } from "./Hamburger";
import { Search } from "./Search";

const AdminRedirect = ({ children }: { children: ReactNode }) => {
  const isIdle = useRouterState({
    select: (state) => !state.isTransitioning && !state.isLoading,
  });

  const navigate = useNavigate();

  const { data: allPrograms } = useCourseProgramsListSuspense();

  useEffect(() => {
    if (isIdle && allPrograms.length == 0) {
      navigate({ to: "/mentor/programs" });
    }
  }, [navigate, isIdle, allPrograms.length]);

  return allPrograms.length > 0 && children;
};

const NoSubjectRedirect = ({
  currentSubject,
  subjects,
}: {
  currentSubject: number | false;
  subjects: Subject[];
}) => {
  const isIdle = useRouterState({
    select: (state) => !state.isTransitioning && !state.isLoading,
  });

  const navigate = useNavigate();

  useEffect(() => {
    if (isIdle && !currentSubject && subjects.length > 0) {
      navigate({
        to: "/course/$subject",
        params: { subject: subjects[0].id },
        replace: true,
      });
    }
  }, [currentSubject, navigate, isIdle, subjects]);

  return null;
};

const Subjects = ({ currentSubject }: { currentSubject: number | false }) => {
  const objectProgramIds = useSelector(
    (state: RootState) => state.filters.objectProgramIds,
  );

  const { data: allSubjects } = useCourseSubjectsListSuspense();

  const subjects = allSubjects.filter(
    (s) =>
      objectProgramIds.length == 0 ||
      objectProgramIds.includes(s.parent_program) ||
      s.id == currentSubject,
  );

  const { isSegel, isChecker, isHanich } = useImmutableUserData();
  const [searchQuery, setSearchQuery] = useState("");

  const obj = subjects.find((subject) => subject.id == currentSubject);

  const searchResults =
    searchQuery === ""
      ? subjects
      : matchSorter(subjects, searchQuery, {
          threshold: matchSorter.rankings.ACRONYM,
          keys: [
            "parent_program_name",
            "symbol",
            "name",
            (item) => `${item.symbol}. ${item.name}`,
            (item) => `${item.symbol}. ${item.name}`,
            (item) => `${item.parent_program_name} / ${item.symbol}. ${item.name}`,
          ],
        });

  // Ensure current subject is included if it exists
  const filteredSubjects =
    obj && !searchResults.some((s) => s.id === obj.id)
      ? [obj, ...searchResults]
      : searchResults;

  const index = obj
    ? filteredSubjects.findIndex((subject) => subject.id == obj.id)
    : -1;

  const subjectName = (subject: Subject) =>
    isHanich ? (
      subject.symbol
    ) : (
      <Tooltip title={`${subject.parent_program_name} \\ ${subject.name}`}>
        <Box sx={{ minWidth: "3rem" }}>{subject.symbol}</Box>
      </Tooltip>
    );

  const navigate = useNavigate();
  const userId = useRouterState({ select: (state) => state.location.hash });

  return (
    <>
      <NoSubjectRedirect currentSubject={currentSubject} subjects={subjects} />
      {isChecker && (
        <Search
          value={searchQuery}
          onChange={setSearchQuery}
          placeholder="Search subjects..."
        />
      )}
      <Tabs
        value={index == -1 ? 0 : index}
        variant="scrollable"
        slotProps={{
          indicator: {
            sx: obj ? { background: obj.color } : { display: "none" },
          },
        }}
      >
        {filteredSubjects.map((subject) => (
          <Tab
            key={subject.id}
            label={subjectName(subject)}
            to="/course/$subject"
            params={{ subject: subject.id }}
            hash={userId}
            sx={{
              color: subject.color,
              "&.Mui-selected": {
                color: subject.color,
              },
            }}
          />
        ))}
      </Tabs>
      {isSegel && (
        <AdminRedirect>
          <ObjectButton edit={false} icon name="Subject">
            {(closeCallback) => (
              <SubjectCreate
                onCreate={(subject) => {
                  closeCallback();
                  setTimeout(
                    () =>
                      navigate({
                        to: "/course/$subject",
                        params: { subject: subject.id },
                      }),
                    100,
                  );
                }}
                onCancel={closeCallback}
              />
            )}
          </ObjectButton>
        </AdminRedirect>
      )}
    </>
  );
};

export const SubjectBar = ({
  currentSubject,
  toggleOpen,
  alwaysOpen,
  open,
}: {
  currentSubject: number | false;
  toggleOpen: () => void;
  alwaysOpen: boolean;
  open: boolean;
}) => {
  const theme = useTheme();

  return (
    <AppBar
      position="fixed"
      sx={{
        top: theme.navBarHeight,
        right: "0",
        justifyContent: "center",
        zIndex: theme.zIndex.subjectBar,
        width: "100%",
        height: theme.subjectBarHeight,
        backgroundColor: "#000000",
      }}
    >
      <Toolbar disableGutters variant="dense">
        <HamburgerMenu
          onClick={toggleOpen}
          open={alwaysOpen || open}
          disabled={alwaysOpen || !currentSubject}
        />
        <Boundary ui>
          <Subjects currentSubject={currentSubject} />
        </Boundary>
      </Toolbar>
    </AppBar>
  );
};
