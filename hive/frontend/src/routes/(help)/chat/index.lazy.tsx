import Box from "@mui/material/Box";
import { createLazyFileRoute } from "@tanstack/react-router";
import { useEffect } from "react";

import { ChatList } from "src/routes/(help)/chat/-components/ChatList";
import { getTitle } from "src/utils/getTitle";

const Chat = () => {
  useEffect(() => {
    document.title = getTitle("Chats");
  }, []);

  return (
    <>
      <ChatList created titlerank="h3" />
      <Box sx={{ m: 4 }} />
    </>
  );
};

export const Route = createLazyFileRoute("/(help)/chat/")({
  component: Chat,
});
