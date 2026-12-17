import BrushIcon from "@mui/icons-material/Brush";
import CleaningServicesIcon from "@mui/icons-material/CleaningServices";
import ColorLensIcon from "@mui/icons-material/ColorLens";
import DeleteIcon from "@mui/icons-material/Delete";
import Box from "@mui/material/Box";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";
import { useState } from "react";

export const SlideshowControlButtons = ({ isDark }: { isDark: boolean }) => {
  const [colorChoice, setColorChoice] = useState(isDark ? "#ffffff" : "#000000");

  return (
    <Box sx={{ position: "absolute", left: 0, bottom: 0, zIndex: 1000, p: 2 }}>
      <Box sx={{ position: "relative" }}>
        <Tooltip title="Draw">
          <IconButton color="info" id="chalkboard-draw">
            <BrushIcon />
          </IconButton>
        </Tooltip>
        <Tooltip title="Erase">
          <IconButton color="info" id="chalkboard-erase">
            <CleaningServicesIcon />
          </IconButton>
        </Tooltip>

        <Tooltip title="Set Color">
          <IconButton sx={{ color: colorChoice }} id="chalkboard-color">
            <label style={{ width: "1em", height: "1em", cursor: "pointer" }}>
              <ColorLensIcon />
              <input
                type="color"
                onChange={(e) => {
                  setColorChoice(e.target.value);
                }}
                style={{
                  visibility: "hidden",
                  width: 0,
                  height: 0,
                  padding: 0,
                  margin: 0,
                  border: "none",
                }}
              />
            </label>
          </IconButton>
        </Tooltip>

        <Tooltip title="Clear Drawings">
          <IconButton color="info" id="chalkboard-clear">
            <DeleteIcon />
          </IconButton>
        </Tooltip>
      </Box>
    </Box>
  );
};
