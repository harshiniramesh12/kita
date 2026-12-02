import { redirect } from "next/navigation";

/** The old Insights page is now the recording history. */
export default function InsightsRedirect({ searchParams }: { searchParams: { open?: string } }) {
  redirect(searchParams.open ? `/history?open=${encodeURIComponent(searchParams.open)}` : "/history");
}
