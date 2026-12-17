import Box from "@mui/material/Box";
import { SxProps, Theme } from "@mui/material/styles";
import { ComponentProps, ReactNode } from "react";
import ReactMarkdown from "react-markdown";
import vscDarkPlus from "react-syntax-highlighter/dist/cjs/styles/prism/vsc-dark-plus";
import Prism from "react-syntax-highlighter/dist/esm/prism";
import remarkGfm from "remark-gfm";

import { sxAsArray } from "src/utils/sxAsArray";

export const Markdown = ({
  children,
  sx,
  CustomImg,
}: {
  children: string;
  sx?: SxProps<Theme> | undefined;
  CustomImg?: (props: ComponentProps<"img">) => ReactNode;
}) => (
  <Box
    sx={[
      {
        whiteSpace: "pre-wrap",
        overflowWrap: "anywhere",
        "& img": {
          maxWidth: "100%",
        },
        "& *": {
          margin: 0,
          padding: 0,
          lineHeight: 1,
        },
        "& li": {
          unicodeBidi: "embed",
          textAlign: "initial",
        },
        "& ol, & ul": { mx: 3, mt: -1.5 },
        "& table": {
          borderCollapse: "collapse",
        },
        "& tr": {
          borderBottom: "1px solid #ccc",
        },
        "& th, & td": {
          p: 1,
        },
      },
      ...sxAsArray(sx),
    ]}
    dir="auto"
  >
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        code: ({ node, children, className, ref, ...props }) => {
          const match = /language-(\w+)/.exec(className ?? "");
          return match ? (
            <Prism
              {...props}
              style={vscDarkPlus}
              language={match[1]}
              PreTag="div"
              showLineNumbers
              wrapLongLines
            >
              {
                // eslint-disable-next-line @typescript-eslint/no-base-to-string
                String(children).replace(/\n$/, "")
              }
            </Prism>
          ) : (
            <code ref={ref} {...props} className={className}>
              {children}
            </code>
          );
        },
        /*****
         * The following block adds dir=auto to all elements.
         *****/
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        p: ({ node, ...props }) => <p dir="auto" {...props} />,
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        a: ({ node, ...props }) => <a dir="auto" {...props} />,
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        blockquote: ({ node, ...props }) => <blockquote dir="auto" {...props} />,
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        em: ({ node, ...props }) => <em dir="auto" {...props} />,
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        h1: ({ node, ...props }) => <h1 dir="auto" {...props} />,
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        h2: ({ node, ...props }) => <h2 dir="auto" {...props} />,
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        h3: ({ node, ...props }) => <h3 dir="auto" {...props} />,
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        h4: ({ node, ...props }) => <h4 dir="auto" {...props} />,
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        h5: ({ node, ...props }) => <h5 dir="auto" {...props} />,
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        h6: ({ node, ...props }) => <h6 dir="auto" {...props} />,
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        ol: ({ node, ...props }) => <ol dir="auto" {...props} />,
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        pre: ({ node, ...props }) => <pre dir="auto" {...props} />,
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        strong: ({ node, ...props }) => <strong dir="auto" {...props} />,
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        ul: ({ node, ...props }) => <ul dir="auto" {...props} />,
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        li: ({ node, ...props }) => <li dir="auto" {...props} />,
        // eslint-disable-next-line react/no-unstable-nested-components,unused-imports/no-unused-vars
        img: ({ node, ...props }) =>
          CustomImg ? <CustomImg {...props} /> : <img {...props} />,
      }}
    >
      {children}
    </ReactMarkdown>
  </Box>
);
