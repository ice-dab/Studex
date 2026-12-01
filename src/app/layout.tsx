import "./globals.css";
import { Inter, Source_Serif_4 } from "next/font/google";
import { LangProvider } from "@/i18n";
import { Header } from "@/components/Header";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter", display: "swap" });
const sourceSerif = Source_Serif_4({ subsets: ["latin"], variable: "--font-source-serif", display: "swap" });

export const metadata = { title: "Studex" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${inter.variable} ${sourceSerif.variable}`}>
      <body className="bg-base font-sans text-ink antialiased">
        <LangProvider>
          <Header />
          <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6">{children}</main>
        </LangProvider>
      </body>
    </html>
  );
}
