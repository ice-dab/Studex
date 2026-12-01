import "./globals.css";
import { LangProvider } from "@/i18n";
import { Header } from "@/components/Header";

export const metadata = { title: "Studex" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <LangProvider>
          <Header />
          <main className="mx-auto max-w-4xl p-6">{children}</main>
        </LangProvider>
      </body>
    </html>
  );
}

