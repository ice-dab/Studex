import { AuthPanel } from "@/components/AuthPanel";

export const metadata = { title: "Sign up — Studex" };

export default function SignupPage() {
  return <AuthPanel initialMode="sign-up" />;
}
