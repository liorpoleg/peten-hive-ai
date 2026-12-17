import SchoolIcon from "@mui/icons-material/School";
import Button from "@mui/material/Button";
import Tooltip from "@mui/material/Tooltip";
import { useState } from "react";

import { useManagementClassesRetrieveSuspense } from "src/backend/api/core";
import { SetLesson } from "src/backend/forms/SetLesson";
import { Boundary } from "src/components/Boundary";
import { ClosableDialog } from "src/components/ClosableDialog";

const ClassLessonDialog = ({
  classroom,
  setIsOpen,
}: {
  classroom: number;
  setIsOpen: (open: boolean) => void;
}) => {
  const { data: currentClass } = useManagementClassesRetrieveSuspense(classroom);
  return (
    <SetLesson
      onCancel={() => {
        setIsOpen(false);
      }}
      onCreate={() => {
        setIsOpen(false);
      }}
      currentClass={currentClass}
    />
  );
};

export const ClassLessonButton = ({
  classroom,
}: {
  classroom: number | undefined;
}) => {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <>
      <Tooltip title={classroom ? "Assign Lesson" : ""}>
        <Button
          variant="contained"
          color="primary"
          onClick={() => {
            setIsOpen(true);
          }}
          sx={{ width: "100%", height: "100%" }}
          disabled={!classroom}
        >
          <SchoolIcon />
        </Button>
      </Tooltip>

      <ClosableDialog
        name="Assign Lesson"
        open={isOpen}
        onClose={() => {
          setIsOpen(false);
        }}
      >
        <Boundary skeleton>
          {classroom && (
            <ClassLessonDialog classroom={classroom} setIsOpen={setIsOpen} />
          )}
        </Boundary>
      </ClosableDialog>
    </>
  );
};
