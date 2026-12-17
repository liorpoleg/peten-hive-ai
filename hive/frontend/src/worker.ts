/* eslint-disable @typescript-eslint/restrict-template-expressions */
import localforage from "localforage";

import type {
  AssignmentNotification,
  CourseUser,
  HelpNotification,
  Notification as HiveNotification,
} from "src/backend/api/core.schemas";
import { StatusEnum } from "src/backend/api/core.schemas";

declare let self: ServiceWorkerGlobalScope;

export type WorkerMessage =
  | { type: "clear" }
  | { type: "notifications"; notifications: HiveNotification[] }
  | {
      type: "student/current-assignment";
      assignment: number | null;
      body: string;
      path: string;
    }
  | { type: "student/toilet"; isInToilet: boolean }
  | { type: "mentor/helps"; helps: HelpNotification[] }
  | { type: "mentor/submissions"; submissions: AssignmentNotification[] }
  | { type: "mentor/statuses"; users: CourseUser[] };

class Storage<T, Default = T> {
  constructor(
    private key: string,
    private defaultFactory: () => Default,
  ) {}

  // localforage can't store null or undefined as a value,
  // so to be generic we wrap the value in an array.
  async get() {
    const value = await localforage.getItem<[T]>(this.key);
    return value !== null ? value[0] : this.defaultFactory();
  }

  async set(value: T) {
    await localforage.setItem<[T]>(this.key, [value]);
  }
}

/**
 * Increment this when making breaking changes to the storage schema,
 * to clear old incompatible data. Otherwise we'll get errors when using
 * the old data and never recover until the data will be cleared.
 */
const schemaVersion = 1;

const lastNotificationIdStorage = new Storage<number>(
  "lastNotificationId",
  () => -Infinity,
);

/**
 * `undefined` until the first data arrives, then the current assignments's id,
 * or `null` when there's no assignment assigned.
 */
const currentAssignmentStorage = new Storage<number | null, undefined>(
  "currentAssignment",
  () => undefined,
);

const isInToiletStorage = new Storage<boolean, undefined>(
  "isInToilet",
  () => undefined,
);

type SeenTimes<T> = Map<number, { state: T; seenTime: Date }>;

const pruneOldSeenTimes = <T>(
  seenTimes: SeenTimes<T>,
  refetchIntervalSeconds = 10,
): SeenTimes<T> => {
  // give some extra time to account for delays and multiple immediately consecutive fetches
  const cutoffSeconds = 2 * refetchIntervalSeconds;

  const cutoff = new Date();
  cutoff.setSeconds(cutoff.getSeconds() - cutoffSeconds);

  return new Map(
    [...seenTimes.entries()].filter(([, { seenTime }]) => seenTime > cutoff),
  );
};

const seenHelpsStorage = new Storage<SeenTimes<Date>>("seenHelps", () => new Map());

const seenSubmissionsStorage = new Storage<SeenTimes<Date>>(
  "seenSubmissions",
  () => new Map(),
);

const statusesStorage = new Storage<SeenTimes<StatusEnum>>(
  "statuses",
  () => new Map(),
);

interface NotificationData {
  url?: string;
}

const sendNotification = (title: string, body: string, path?: string) => {
  if (Notification.permission === "granted") {
    self.registration.showNotification(title, {
      icon: "/static/notification.png",
      badge: "/static/notification.png",
      body,
      data: {
        url: path && `${self.location.origin}/${path}`,
      } satisfies NotificationData,
    });
  }
};

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  const { url } = event.notification.data as NotificationData;
  if (url !== undefined) {
    self.clients.openWindow(url);
  }
});

const assignmentNotificationTitle = (notification: HiveNotification) =>
  `Exercise: ${notification.exercise_name}`;

const helpNotificationTitle = (notification: HiveNotification) =>
  `${
    notification.help_type
      ? notification.help_type == "Chat"
        ? "Chat"
        : `${notification.help_type} Help`
      : notification.exercise_name
  }${notification.help_title && ": "}${notification.help_title}`;

const staffNotificationTitle = (notification: HiveNotification) =>
  `From ${notification.from_user_name} about ${notification.for_user_name}`;

const studentNotificationTitle = (notification: HiveNotification) =>
  notification.for_user_name
    ? `${notification.response_type} (${notification.for_user_name})`
    : notification.response_type;

const hiveNotification = (notification: HiveNotification) => {
  const hashtag = notification.for_user ? `#${notification.for_user}` : "";
  const path = notification.help
    ? notification.help_type == "Chat"
      ? `chat/${notification.help}`
      : `help/${notification.help}`
    : `course/${notification.subject}/${notification.module}/${notification.exercise}${hashtag}`;

  const isStudent =
    notification.from_user && notification.exercise_name && !notification.for_user;
  const content = isStudent
    ? (notification.comment ?? "")
    : `${
        notification.help
          ? helpNotificationTitle(notification)
          : assignmentNotificationTitle(notification)
      }${notification.comment ? "- " : ""}${notification.comment ?? ""}`;

  const title = isStudent
    ? notification.exercise_name
    : notification.from_user
      ? staffNotificationTitle(notification)
      : studentNotificationTitle(notification);

  sendNotification(title, content, path);
};

const helpNotification = (help: HelpNotification) => {
  sendNotification("Help", `New Help By ${help.user_name}`, `help/${help.id}`);
};

const submissionNotification = (assignment: AssignmentNotification) => {
  sendNotification(
    "Submission",
    `${assignment.user_name} submitted an exercise`,
    `course/${assignment.subject}/${assignment.module}/${assignment.exercise}#${assignment.user}`,
  );
};

const notificationStatuses: Partial<Record<StatusEnum, string>> = {
  [StatusEnum.Raised_Hand]: "raised their hand",
  [StatusEnum.Toilet_Request]: "asked to go to the toilet",
};

const statusNotificationIfRelevant = (user: CourseUser) => {
  const statusMessage = notificationStatuses[user.status];
  if (statusMessage !== undefined) {
    sendNotification(
      user.status,
      // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
      `${user.number!} - ${user.first_name!} ${user.last_name!} ${statusMessage}`,
      `mentor/students?id=${user.id}`,
    );
  }
};

const notifyNewItems = async <T extends { id: number }, S>(
  items: T[],
  seenStorage: Storage<SeenTimes<S>>,
  getState: (item: T) => S,
  shouldNotify: (item: T, lastState: S | undefined) => boolean,
  notify: (item: T) => void,
  refetchIntervalSeconds?: number,
) => {
  const seenItems = await seenStorage.get();

  const prunedSeenItems = pruneOldSeenTimes(seenItems, refetchIntervalSeconds);

  items
    .filter((item) => shouldNotify(item, prunedSeenItems.get(item.id)?.state))
    .forEach(notify);

  const now = new Date();
  const newSeenItems = items.map(
    (item) => [item.id, { state: getState(item), seenTime: now }] as const,
  );
  const mergedSeenItems = new Map([...prunedSeenItems, ...newSeenItems]);

  await seenStorage.set(mergedSeenItems);
};

self.onmessage = async (event) => {
  const message = event.data as WorkerMessage;
  switch (message.type) {
    case "clear":
      await localforage.clear();
      break;

    case "notifications": {
      const lastNotificationId = await lastNotificationIdStorage.get();

      message.notifications
        .filter((n) => n.id > lastNotificationId)
        .forEach(hiveNotification);

      await lastNotificationIdStorage.set(
        Math.max(
          ...message.notifications.map((n) => n.id),
          // include last notification in case it was read and doesn't exist anymore
          lastNotificationId,
        ),
      );
      break;
    }

    case "student/current-assignment": {
      const currentAssignment = await currentAssignmentStorage.get();
      if (message.assignment === currentAssignment) break;

      if (currentAssignment !== undefined && message.assignment !== null) {
        sendNotification("New Exercise", message.body, message.path);
      }
      await currentAssignmentStorage.set(message.assignment);
      break;
    }

    case "student/toilet": {
      const isInToilet = await isInToiletStorage.get();
      if (message.isInToilet === isInToilet) break;

      if (isInToilet !== undefined && message.isInToilet) {
        sendNotification("Toilet", "You May Go");
      }
      await isInToiletStorage.set(message.isInToilet);
      break;
    }

    case "mentor/helps":
      await notifyNewItems(
        message.helps,
        seenHelpsStorage,
        (h) => new Date(h.last_staff_updated),
        (h, lastSeen) => !lastSeen || new Date(h.last_staff_updated) > lastSeen,
        helpNotification,
      );
      break;

    case "mentor/submissions":
      await notifyNewItems(
        message.submissions,
        seenSubmissionsStorage,
        (s) => new Date(s.last_staff_updated),
        (s, lastSeen) => !lastSeen || new Date(s.last_staff_updated) > lastSeen,
        submissionNotification,
      );
      break;

    case "mentor/statuses":
      await notifyNewItems(
        message.users,
        statusesStorage,
        (u) => u.status,
        (u, lastStatus) => !!lastStatus && lastStatus !== u.status,
        statusNotificationIfRelevant,
      );
      break;
  }
};

localforage.config({
  // We use IndexedDB as service workers can't use localStorage,
  // and anyway it's nice we can save Dates and Maps directly.
  driver: localforage.INDEXEDDB,
  name: "service-worker",
});

self.addEventListener("install", (event) => {
  event.waitUntil(self.skipWaiting()); // Activate worker immediately
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      const savedVersion = await localforage.getItem<number>("version");
      if (savedVersion !== schemaVersion) {
        await localforage.clear();
        await localforage.setItem("version", schemaVersion);
      }

      await self.clients.claim(); // Become available to all pages
    })(),
  );
});
