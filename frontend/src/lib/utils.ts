export const BACKEND_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000";

export function getUserId(): string {
  if (typeof window === "undefined") return "";
  let id = localStorage.getItem("garvis_user_id");
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem("garvis_user_id", id);
  }
  return id;
}
