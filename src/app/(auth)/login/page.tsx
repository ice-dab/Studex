import { AuthPanel } from "@/components/AuthPanel";

export const metadata = { title: "Log in — Studex" };

export default function LoginPage() {
  return <AuthPanel initialMode="sign-in" />;
}
