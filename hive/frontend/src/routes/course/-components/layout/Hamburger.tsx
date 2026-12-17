import IconButton from "@mui/material/IconButton";
import { motion } from "framer-motion";

export const HamburgerMenu = ({
  open,
  onClick,
  disabled,
}: {
  open: boolean;
  onClick: () => void;
  disabled: boolean;
}) => {
  const lineStyle = {
    width: "24px",
    height: "2px",
    backgroundColor: "currentColor",
  };

  const variants = {
    top: {
      closed: { rotate: 0, y: -6 },
      open: { rotate: 45, y: 0 },
    },
    middle: {
      closed: { opacity: 1 },
      open: { opacity: 0 },
    },
    bottom: {
      closed: { rotate: 0, y: 6 },
      open: { rotate: -45, y: 0 },
    },
  };

  return (
    <IconButton sx={{ mx: 1 }} onClick={onClick} disabled={disabled} color="inherit">
      <motion.div
        animate={open ? "open" : "closed"}
        initial="closed"
        style={{
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          alignItems: "center",
          width: "24px",
          height: "24px",
          position: "relative",
        }}
      >
        <motion.div
          variants={variants.top}
          transition={{ duration: 0.3 }}
          style={{ ...lineStyle, position: "absolute" }}
        />
        <motion.div
          variants={variants.middle}
          transition={{ duration: 0.2 }}
          style={lineStyle}
        />
        <motion.div
          variants={variants.bottom}
          transition={{ duration: 0.3 }}
          style={{ ...lineStyle, position: "absolute" }}
        />
      </motion.div>
    </IconButton>
  );
};
