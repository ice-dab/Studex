import { redirect } from "next/navigation";

// Wave 8: dashboard v2 moved to /dashboard; /dashboard2 is a legacy alias.
export default function Dashboard2Page() {
  redirect("/dashboard");
}
