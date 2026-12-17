import LockResetIcon from "@mui/icons-material/LockReset";
import Button from "@mui/material/Button";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogContentText from "@mui/material/DialogContentText";
import Tooltip from "@mui/material/Tooltip";
import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import {
  useManagementClassesRetrieveSuspense,
  useManagementClassesUnassignOverrideQueuesPartialUpdate,
} from "src/backend/api/core";
import { CourseUser } from "src/backend/api/core.schemas";
import { Boundary } from "src/components/Boundary";
import { ClosableDialog } from "src/components/ClosableDialog";

const ClassUnassignOverrideDialog = ({
  classroom,
  setIsOpen,
  students,
}: {
  classroom: number;
  setIsOpen: (open: boolean) => void;
  students: CourseUser[];
}) => {
  const queryClient = useQueryClient();
  const { data: currentClass } = useManagementClassesRetrieveSuspense(classroom);

  const [isLoading, setIsLoading] = useState(false);
  const overrideQueueMutation =
    useManagementClassesUnassignOverrideQueuesPartialUpdate({
      mutation: {
        onSuccess: () => {
          setIsOpen(false);
          setIsLoading(false);
          queryClient.invalidateQueries({
            queryKey: ["api", "core", "management", "users"],
          });
        },
      },
    });

  const studentsWithOverride = students.filter((student) => student.override_queue);

  return (
    <>
      <DialogContent>
        <DialogContentText>
          This will unassign all override queues to the students in{" "}
          {currentClass.name} and make their class queue active.
          <br />
          <br />
          <strong>
            {studentsWithOverride.length
              ? `Number of Students this will affect: ${studentsWithOverride.length}`
              : "No students have override queues assigned to them."}
            {studentsWithOverride.map((student) => (
              <li key={student.id}>{student.display_name}</li>
            ))}
          </strong>
        </DialogContentText>
      </DialogContent>
      <DialogActions>
        <Button
          onClick={() => {
            setIsOpen(false);
          }}
          color="primary"
          disabled={isLoading}
        >
          Cancel
        </Button>
        <Button
          onClick={() => {
            overrideQueueMutation.mutate({ id: currentClass.id, data: {} });
          }}
          color="primary"
          variant="contained"
        >
          {isLoading ? "Applying..." : "Apply"}
        </Button>
      </DialogActions>
    </>
  );
};

export const ClassUnassignOverrideButton = ({
  classroom,
  disabled,
  students,
}: {
  classroom: number | undefined;
  disabled: boolean;
  students: CourseUser[];
}) => {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <>
      <Tooltip
        title={
          disabled
            ? "No student has an override queue"
            : "Unassign All Override Queues"
        }
      >
        <span style={{ display: "inline-flex", width: "100%", height: "100%" }}>
          <Button
            disabled={disabled}
            variant="contained"
            color="primary"
            onClick={() => {
              setIsOpen(true);
            }}
            sx={{ width: "100%", height: "100%" }}
          >
            <LockResetIcon />
          </Button>
        </span>
      </Tooltip>

      <ClosableDialog
        name="Unassign Override Queues"
        open={isOpen}
        onClose={() => {
          setIsOpen(false);
        }}
      >
        <Boundary skeleton>
          {classroom && (
            <ClassUnassignOverrideDialog
              classroom={classroom}
              setIsOpen={setIsOpen}
              students={students}
            />
          )}
        </Boundary>
      </ClosableDialog>
    </>
  );
};
