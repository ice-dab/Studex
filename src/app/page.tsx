import { redirect } from "next/navigation";
import LandingPage from "./landing/page";

// ponytail: root serves the landing first; app starts at /dashboard, CTA /login.
export default function RootPage() {
  return <LandingPage />;
}
