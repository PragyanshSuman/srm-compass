import type { Metadata } from "next";
import "./globals.css";
import { ThemeProvider, THEME_INIT } from "@/lib/theme";

export const metadata: Metadata = {
  title: "SRM Portal",
  description: "Attendance, marks, timetable and planner for SRMIST students.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT }} />
      </head>
      <body>
        <ThemeProvider>{children}</ThemeProvider>
      </body>
    </html>
  );
}
