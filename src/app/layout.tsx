import "./globals.css";
import "@/styles/design-tokens.css";
import { Inter, Newsreader, Poppins, JetBrains_Mono } from "next/font/google";
import { LangProvider } from "@/i18n";
import { Header } from "@/components/Header";
import { INLINE_SCRIPT } from "@/lib/chunk-recover";
import { RootFrame } from "@/components/v2/AppChrome";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter", display: "swap" });
const poppins = Poppins({ weight: ["400", "500", "600", "700"], subsets: ["latin"], variable: "--font-poppins", display: "swap" });
const jetbrains = JetBrains_Mono({ subsets: ["latin"], variable: "--font-jetbrains", display: "swap" });
// Auth redesign (design.md §5): Newsreader 400 headline/serif; fallback stack in CSS.
const newsreader = Newsreader({ weight: ["400"], style: ["normal"], subsets: ["latin"], variable: "--font-newsreader", display: "swap", adjustFontFallback: false });

export const metadata = { title: "Situdex — Credibility you can see" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${inter.variable} ${poppins.variable} ${jetbrains.variable} ${newsreader.variable}`}>
      <head>
        <script dangerouslySetInnerHTML={{ __html: INLINE_SCRIPT }} />
      </head>
      <body className="bg-base font-sans text-ink antialiased">
        <LangProvider>
          <Header />
          {/* w16: RootFrame — path app di-render dalam shell v2 (AppChrome),
              sisanya tetap <main> lama (landing/login/onboarding/detail). */}
          <RootFrame>{children}</RootFrame>
        </LangProvider>
      </body>
    </html>
  );
}
