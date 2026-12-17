import Box from "@mui/material/Box";
import Drawer from "@mui/material/Drawer";
import List from "@mui/material/List";
import ListItem from "@mui/material/ListItem";
import ListItemText from "@mui/material/ListItemText";
import { useTheme } from "@mui/material/styles";
import { useRouterState } from "@tanstack/react-router";
import { ReactNode } from "react";

import { Clearance } from "src/backend/api/core.enums";
import { Boundary } from "src/components/Boundary";
import { ListItemButton } from "src/components/Links";
import { Protector } from "src/routes/login/-components/Protector";

const drawerWidth = 240;

const DrawerLink = ({
  name,
  path,
  depth,
}: {
  name: string;
  path: string;
  depth: number;
}) => {
  const currentPath = useRouterState({
    select: (state) => decodeURI(state.location.pathname.slice("/docs/".length)),
  });
  const isCurrent =
    currentPath == path || (currentPath == "" && path == "00 - index");
  return (
    <ListItem disablePadding>
      <ListItemButton
        sx={{ pl: depth ? depth * 4 : undefined }}
        selected={isCurrent}
        to="/docs/$"
        params={{ _splat: path }}
      >
        <ListItemText primary={name} />
      </ListItemButton>
    </ListItem>
  );
};

const modules = import.meta.glob("../-docs/**/*.mdx", {
  import: "default",
});

export const DocsLayout = ({ children }: { children?: ReactNode }) => {
  const theme = useTheme();

  const names = Object.keys(modules)
    // Remove path from names
    .map((moduleName) => moduleName.slice("../-docs/".length, -".mdx".length))
    // Split file into folders
    .map((path) => [path, path.split("/")] as [string, string[]])
    // Rename index files
    // / 00 - index.mdx -> / overview
    // / {anything} / 00 - index.mdx -> / {anything}
    // / {anything} / {anything}.mdx -> / {anything} / {anything}.mdx
    .map(
      ([path, name]) =>
        [
          path,
          name[name.length - 1] == "00 - index"
            ? name.length == 1
              ? ["00 - Overview"]
              : name.slice(0, -1)
            : name,
        ] as [string, string[]],
    );

  return (
    <Protector requiredClearance={Clearance.Segel}>
      <Box sx={{ display: "flex" }}>
        <Drawer
          variant="permanent"
          anchor="left"
          sx={{
            width: drawerWidth,
            flexShrink: 0,
            "& .MuiDrawer-paper": {
              width: drawerWidth,
              height: `calc(100% - ${theme.navBarHeight}px)`,
              top: `${theme.navBarHeight}px`,
            },
          }}
        >
          <List>
            {names.map(([path, nesting]) => {
              const name = nesting.slice(-1)[0];

              if (name == "index") {
                return (
                  <DrawerLink
                    key={path}
                    name={nesting.slice(-1)[0]}
                    path={path}
                    depth={nesting.length > 2 ? nesting.length - 2 : 0}
                  />
                );
              }
              return (
                <DrawerLink
                  key={path}
                  name={nesting.slice(-1)[0]}
                  path={path}
                  depth={nesting.length - 1}
                />
              );
            })}
          </List>
        </Drawer>
        <Box>
          <Boundary>{children}</Boundary>
        </Box>
      </Box>
    </Protector>
  );
};
