import type { WorkerMessage } from "src/worker";

export const messageWorker = (data: WorkerMessage) => {
  if (navigator.serviceWorker.controller) {
    navigator.serviceWorker.controller.postMessage(data);
  }
};
