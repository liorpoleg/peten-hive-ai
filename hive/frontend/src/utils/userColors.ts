import { pink, yellow, blue } from "@mui/material/colors";

import { Clearance } from "src/backend/api/core.enums";
import { GenderEnum } from "src/backend/api/core.schemas";

export const avatarColor = (gender: GenderEnum, clearance: Clearance) =>
  clearance >= Clearance.Checker ? "#757575" : genderColor(gender);

export const genderColor = (gender: GenderEnum) =>
  gender == "Female" ? pink[500] : gender == "NonBinary" ? yellow[700] : blue[500];
