import ViewColumnIcon from "@mui/icons-material/ViewColumn";
import Button from "@mui/material/Button";
import Tooltip from "@mui/material/Tooltip";
import { useState } from "react";

import { useManagementClassesRetrieveSuspense } from "src/backend/api/core";
import { SetQueue } from "src/backend/forms/SetQueue";
import { Boundary } from "src/components/Boundary";
import { ClosableDialog } from "src/components/ClosableDialog";

const ClassQueueDialog = ({
  classroom,
  setIsOpen,
}: {
  classroom: number;
  setIsOpen: (open: boolean) => void;
}) => {
  const { data: currentClass } = useManagementClassesRetrieveSuspense(classroom);
  return (
    <SetQueue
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

export const ClassQueueButton = ({
  classroom,
}: {
  classroom: number | undefined;
}) => {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <>
      <Tooltip title={classroom ? "Assign Queue" : ""}>
        <Button
          variant="contained"
          color="primary"
          onClick={() => {
            setIsOpen(true);
          }}
          sx={{ width: "100%", height: "100%" }}
          disabled={!classroom}
        >
          <ViewColumnIcon />
        </Button>
      </Tooltip>

      <ClosableDialog
        name="Assign Queue"
        open={isOpen}
        onClose={() => {
          setIsOpen(false);
        }}
      >
        <Boundary skeleton>
          {classroom && (
            <ClassQueueDialog classroom={classroom} setIsOpen={setIsOpen} />
          )}
        </Boundary>
      </ClosableDialog>
    </>
  );
};
