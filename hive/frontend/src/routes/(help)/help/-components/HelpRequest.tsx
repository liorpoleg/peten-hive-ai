import QuestionMarkIcon from "@mui/icons-material/QuestionMark";
import Box from "@mui/material/Box";
import FormControl from "@mui/material/FormControl";
import IconButton from "@mui/material/IconButton";
import InputLabel from "@mui/material/InputLabel";
import MenuItem from "@mui/material/MenuItem";
import Select from "@mui/material/Select";
import TextField from "@mui/material/TextField";
import Tooltip from "@mui/material/Tooltip";
import { useState } from "react";

import { HelpTypeEnum } from "src/backend/api/core.schemas";
import { HelpResponseCreate } from "src/backend/forms/HelpResponse";
import { ClosableDialog } from "src/components/ClosableDialog";
import { ErrorPrompt } from "src/components/MessagePrompt";

export const HelpRequest = ({
  exercise = null,
  lecture = false,
}: {
  exercise?: number | null;
  lecture?: boolean;
}) => {
  const [modal, setModal] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [helpType, setHelpType] = useState<HelpTypeEnum>(
    exercise ? "Exercise" : "Error",
  );

  const [title, setTitle] = useState("");

  return (
    <>
      <Tooltip title="Ask for Help">
        <IconButton
          onClick={() => {
            setModal(true);
          }}
          color="primary"
        >
          <QuestionMarkIcon />
        </IconButton>
      </Tooltip>
      <ClosableDialog
        name={
          <>
            Ask for
            <Box sx={{ px: 2, display: "inline-block" }}>
              <FormControl>
                <InputLabel>Type</InputLabel>
                <Select
                  value={helpType}
                  label="Type"
                  onChange={(e) => {
                    setHelpType(e.target.value as HelpTypeEnum);
                  }}
                >
                  {exercise && (
                    <MenuItem value={HelpTypeEnum.Exercise}>
                      {lecture ? "Lecture" : HelpTypeEnum.Exercise}
                    </MenuItem>
                  )}
                  {Object.values(HelpTypeEnum)
                    .filter((type) => type != HelpTypeEnum.Exercise)
                    .map((type) => (
                      <MenuItem key={type} value={type}>
                        {type}
                      </MenuItem>
                    ))}
                </Select>
              </FormControl>
            </Box>
            Help
          </>
        }
        open={modal}
        onClose={() => {
          setModal(false);
        }}
      >
        <TextField
          label="Title"
          onChange={(e) => {
            setTitle(e.target.value);
          }}
          value={title}
          sx={{ width: "100%", mb: 2 }}
          slotProps={{
            htmlInput: { maxLength: 30 },
          }}
        />
        <HelpResponseCreate
          helpType={helpType}
          title={title}
          exercise={exercise ?? undefined}
          onCreate={() => {
            setModal(false);
          }}
          onCancel={() => {
            setModal(false);
          }}
        />
      </ClosableDialog>
      <ErrorPrompt
        message={errorMessage}
        onClose={() => {
          setErrorMessage("");
        }}
      />
    </>
  );
};
