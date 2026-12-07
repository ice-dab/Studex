import "./globals.css";
import "@/styles/design-tokens.css";
import "next/font/google";
import { Inter, Newsreader, Poppins, JetBrains_Mono } from "next/font/google";
import type { Metadata } from "next";
import { LangProvider } from "@/i18n";
import { Header } from "@/components/Header";
import { INLINE_SCRIPT } from "@/lib/chunk-recover";
import { RootFrame } from "@/components/v2/AppChrome";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter", display: "swap" });
const poppins = Poppins({ weight: ["400", "500", "600", "700"], subsets: ["latin"], variable: "--font-poppins", display: "swap" });
const jetbrains = JetBrains_Mono({ subsets: ["latin"], variable: "--font-jetbrains", display: "swap" });
// Auth redesign (design.md §5): Newsreader 400 headline/serif; fallback stack in CSS.
const newsreader = Newsreader({ weight: ["400"], style: ["normal"], subsets: ["latin"], variable: "--font-newsreader", display: "swap", adjustFontFallback: false });

const SITE = "https://situdex.space";
const DESCRIPTION =
  "Situdex grades every source on four visible signals — citation band, retraction status, predatory checklist and metadata — so you know what is safe to cite before you cite it.";

export const metadata: Metadata = {
  metadataBase: new URL(SITE),
  title: { default: "Situdex — Credibility you can see", template: "%s — Situdex" },
  description: DESCRIPTION,
  applicationName: "Situdex",
  openGraph: {
    title: "Situdex — Credibility you can see",
    description: DESCRIPTION,
    type: "website",
    url: SITE,
    siteName: "Situdex",
  },
  twitter: { card: "summary" },
  icons: { icon: "/favicon-512.png" },
};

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
