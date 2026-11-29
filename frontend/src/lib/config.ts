function envFlag(value: string | undefined, fallback: boolean): boolean {
  if (value === undefined) return fallback;
  return !["0", "false", "off", "no"].includes(value.toLowerCase());
}

function positiveInt(value: string | undefined, fallback: number): number {
  if (value === undefined) return fallback;
  const parsed = Number(value);
  return Number.isFinite(parsed) && parsed > 0 ? Math.floor(parsed) : fallback;
}

// Non-secret UI flags only (D-022/D-027). Never put secrets in NEXT_PUBLIC_*.
export const registrationEnabled = envFlag(process.env.NEXT_PUBLIC_REGISTRATION_ENABLED, true);
export const publicChatEnabled = envFlag(process.env.NEXT_PUBLIC_PUBLIC_CHAT_ENABLED, false);

// Client-side guard only; the backend enforces the authoritative upload limits.
export const maxUploadBytes = positiveInt(process.env.NEXT_PUBLIC_MAX_UPLOAD_BYTES, 52_428_800);
export const acceptedUploadExtensions = [".pdf"] as const;
