import "./globals.css";
import { Inter, Source_Serif_4, Poppins, JetBrains_Mono } from "next/font/google";
import { LangProvider } from "@/i18n";
import { Header } from "@/components/Header";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter", display: "swap" });
const sourceSerif = Source_Serif_4({ subsets: ["latin"], variable: "--font-source-serif", display: "swap" });
const poppins = Poppins({ weight: ["400", "500", "600", "700"], subsets: ["latin"], variable: "--font-poppins", display: "swap" });
const jetbrains = JetBrains_Mono({ subsets: ["latin"], variable: "--font-jetbrains", display: "swap" });

export const metadata = { title: "Studex — Credibility you can see" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${inter.variable} ${sourceSerif.variable} ${poppins.variable} ${jetbrains.variable}`}>
      <body className="bg-base font-sans text-ink antialiased">
        <LangProvider>
          <Header />
          <main className="mx-auto max-w-6xl px-4 py-6 sm:px-6">{children}</main>
        </LangProvider>
      </body>
    </html>
  );
}
