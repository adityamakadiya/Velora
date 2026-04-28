import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
  title: 'Velora — AI-Powered Company OS',
  description:
    'Deploy AI agents across your business. Marketing, Sales, Finance, HR, and Ops — all orchestrated by a CEO Agent. One founder. Full company output.',
  keywords: ['AI agents', 'solopreneur', 'business automation', 'AI office'],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
