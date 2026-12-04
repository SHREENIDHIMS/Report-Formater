import { getSessionUser } from "@/server/auth/session";
import { navFor } from "@/server/auth/nav";
import { NavigationChrome } from "./NavigationChrome";
import { unreadCount } from "@/server/notifications/service";
import { connection } from "next/server";

export async function PrimaryNav() {
  // Auth.js can create a CSRF token before reading cookies; keep that entropy out of prerendering.
  await connection();
  const user = await getSessionUser();
  return <NavigationChrome items={user ? navFor(user.roles) : []} userName={user?.name ?? null} unread={user ? await unreadCount(user) : 0} />;
}
