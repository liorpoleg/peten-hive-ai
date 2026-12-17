/*
 * Note: This file does not update automatically.
 * DRF-Spectacular outputs enum values in the description: https://github.com/tfranzel/drf-spectacular/pull/952
 * But Orval does not seem to support this for now.
 */

export enum QueueType {
  User = 1,
  Program,
  Subject,
  Module,
}

export enum Clearance {
  Logged_Out = 0,
  Hanich = 1,
  Checker = 2,
  Segel = 3,
  Admin = 5,
}

export const clearanceName = (clearance: Clearance) => {
  switch (clearance) {
    case Clearance.Hanich:
      return "Hanich" as const;
    case Clearance.Checker:
      return "Checker" as const;
    case Clearance.Segel:
      return "Segel" as const;
    case Clearance.Admin:
      return "Admin" as const;
    case Clearance.Logged_Out:
      throw new Error("Tried to get clearance name for Clearance.Logged_Out");
  }
};
