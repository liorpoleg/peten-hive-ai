import Box from "@mui/material/Box";

import { HelpStatusEnum } from "src/backend/api/core.schemas";
import { TextFilter } from "src/filters/TextFilter";

import { HelpStatusIcon } from "./HelpStatusIcon";
import { helpStatusNames } from "./utils";

export const HelpStatusFilter = ({
  value,
  setValue,
}: {
  value: HelpStatusEnum[];
  setValue: (value: HelpStatusEnum[]) => void;
}) => (
  <TextFilter
    setText={setValue}
    text={value}
    options={helpStatusNames}
    label="Status"
    name="status"
    iconRender={(option) => (
      <Box sx={{ display: "flex" }}>
        <HelpStatusIcon status={option} />
      </Box>
    )}
    customRender={(option) => (
      <>
        <HelpStatusIcon status={option} />
        <Box sx={{ pl: 1 }}>{option}</Box>
      </>
    )}
  />
);
