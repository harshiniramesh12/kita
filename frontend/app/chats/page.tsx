import { redirect } from "next/navigation";

/** The old Chat page is now the pronunciation workspace. */
export default function ChatsRedirect() {
  redirect("/workspace");
}
