import { redirect } from "next/navigation";

// ponytail: root goes straight to the app; landing page lives at /landing.
export default function RootPage() {
  redirect("/dashboard");
}
