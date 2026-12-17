import { createTheme } from "@mui/material/styles";
import "@fontsource-variable/open-sans";
import "@fontsource/miriam-libre";

export const theme = createTheme({
  typography: {
    h3: {
      fontWeight: "bold",
    },
    h4: {
      fontWeight: "bold",
    },
    fontFamily: "Open Sans Variable",
  },
  palette: {
    mode: "dark",
    primary: {
      main: import.meta.env.HIVE_PRIMARY_COLOR,
    },
    secondary: {
      main: import.meta.env.HIVE_SECONDARY_COLOR,
    },
  },
  zIndex: {
    drawer: 1100,
    subjectBar: 1150,
    appBar: 1200,
  },
  drawerWidth: 300,
  navBarHeight: 72,
  subjectBarHeight: 48,
  matrixSize: 105,
  components: {
    MuiTypography: {
      defaultProps: {
        dir: "auto",
      },
      styleOverrides: {
        root: { textAlign: "start" },
      },
    },
    MuiTextField: {
      defaultProps: {
        inputProps: {
          dir: "auto",
        },
      },
    },
    MuiTooltip: {
      defaultProps: {
        PopperProps: {
          dir: "auto",
        },
        disableInteractive: true,
      },
    },
  },
});
