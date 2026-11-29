export function MockBanner() {
  return (
    <div
      role="status"
      aria-label="Mock API"
      className="bg-warning text-background px-4 py-2 text-center text-sm font-medium"
    >
      Mock API — no real documents or chats. Mock mode is dev/test only.
    </div>
  );
}
