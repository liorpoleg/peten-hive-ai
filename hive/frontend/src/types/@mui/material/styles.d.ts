// eslint-disable-next-line unused-imports/no-unused-imports
import { Theme, ThemeOptions, ZIndex } from "@mui/material/styles";

declare module "@mui/material/styles" {
  interface Theme {
    drawerWidth: number;
    navBarHeight: number;
    subjectBarHeight: number;
    matrixSize: number;
  }

  interface ThemeOptions {
    drawerWidth?: number;
    navBarHeight?: number;
    subjectBarHeight?: number;
    matrixSize?: number;
  }

  interface ZIndex {
    subjectBar: number;
  }
}
