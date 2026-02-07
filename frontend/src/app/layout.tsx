import type { Metadata } from 'next'
import { Inter, JetBrains_Mono } from 'next/font/google'
import './globals.css'
import { Providers } from './providers'
import { Toaster } from 'react-hot-toast'

const inter = Inter({ 
  subsets: ['latin'],
  variable: '--font-geist-sans',
})

const jetbrainsMono = JetBrains_Mono({ 
  subsets: ['latin'],
  variable: '--font-geist-mono',
})

export const metadata: Metadata = {
  title: 'Email Agent | AI-Powered Email Assistant',
  description: 'Autonomous email management with ML-powered classification, smart replies, and intelligent automation',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" className="dark">
      <body className={`${inter.variable} ${jetbrainsMono.variable} font-sans antialiased`}>
        <Providers>
          {children}
          <Toaster
            position="bottom-right"
            toastOptions={{
              className: 'glass-card text-surface-100',
              duration: 4000,
              style: {
                background: 'rgba(30, 41, 59, 0.9)',
                color: '#f1f5f9',
                border: '1px solid rgba(71, 85, 105, 0.5)',
              },
            }}
          />
        </Providers>
      </body>
    </html>
  )
}

