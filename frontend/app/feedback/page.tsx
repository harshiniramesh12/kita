import { redirect } from "next/navigation";

/** Feedback now lives in History. */
export default function FeedbackRedirect() {
  redirect("/history");
}
