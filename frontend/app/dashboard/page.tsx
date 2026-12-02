import { redirect } from "next/navigation";

/** The dashboard was removed to keep the app simple. */
export default function DashboardRedirect() {
  redirect("/workspace");
}
