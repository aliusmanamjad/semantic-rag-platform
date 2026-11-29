import { authHandlers } from "./auth";
import { catalogHandlers } from "./catalog";
import { chatHandlers } from "./chat";

export const handlers = [...authHandlers, ...catalogHandlers, ...chatHandlers];
