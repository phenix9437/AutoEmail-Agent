'use client'

import { motion } from 'framer-motion'
import { Mail, Sparkles, Shield, Zap, Bot, ChevronRight } from 'lucide-react'
import Link from 'next/link'

export default function HomePage() {
  return (
    <main className="min-h-screen bg-surface-950 relative overflow-hidden">
      {/* Background Effects */}
      <div className="absolute inset-0 bg-gradient-to-br from-primary-950/50 via-surface-950 to-accent-950/30" />
      <div className="absolute top-0 left-1/4 w-96 h-96 bg-primary-500/10 rounded-full blur-3xl" />
      <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-accent-500/10 rounded-full blur-3xl" />
      
      <div className="relative z-10">
        {/* Header */}
        <header className="px-6 py-4">
          <nav className="max-w-7xl mx-auto flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="p-2 bg-gradient-to-br from-primary-500 to-accent-500 rounded-xl">
                <Mail className="w-6 h-6 text-white" />
              </div>
              <span className="text-xl font-bold text-surface-100">Email Agent</span>
            </div>
            <div className="flex items-center gap-4">
              <Link 
                href="/login"
                className="px-4 py-2 text-surface-300 hover:text-surface-100 transition-colors"
              >
                Sign In
              </Link>
              <Link 
                href="/login"
                className="btn-primary flex items-center gap-2"
              >
                Get Started
                <ChevronRight className="w-4 h-4" />
              </Link>
            </div>
          </nav>
        </header>

        {/* Hero Section */}
        <section className="px-6 pt-20 pb-32">
          <div className="max-w-7xl mx-auto text-center">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6 }}
            >
              <div className="inline-flex items-center gap-2 px-4 py-2 bg-surface-800/50 rounded-full border border-surface-700/50 mb-8">
                <Sparkles className="w-4 h-4 text-accent-400" />
                <span className="text-sm text-surface-300">Powered by Advanced AI</span>
              </div>
              
              <h1 className="text-5xl md:text-7xl font-bold mb-6">
                <span className="text-surface-100">Your Intelligent</span>
                <br />
                <span className="text-gradient">Email Assistant</span>
              </h1>
              
              <p className="text-xl text-surface-400 max-w-2xl mx-auto mb-12">
                Autonomous email management with ML-powered classification, 
                smart reply generation, and intelligent automation that learns your style.
              </p>
              
              <div className="flex flex-col sm:flex-row gap-4 justify-center">
                <Link href="/login" className="btn-primary text-lg px-8 py-3 flex items-center justify-center gap-2">
                  <Bot className="w-5 h-5" />
                  Start Free Trial
                </Link>
                <Link href="#features" className="btn-secondary text-lg px-8 py-3">
                  Learn More
                </Link>
              </div>
            </motion.div>
            
            {/* Stats */}
            <motion.div 
              initial={{ opacity: 0, y: 40 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.3 }}
              className="grid grid-cols-3 gap-8 max-w-3xl mx-auto mt-20"
            >
              {[
                { value: '95%', label: 'Classification Accuracy' },
                { value: '10x', label: 'Faster Response' },
                { value: '24/7', label: 'Automated Processing' },
              ].map((stat, i) => (
                <div key={i} className="text-center">
                  <div className="text-4xl font-bold text-gradient">{stat.value}</div>
                  <div className="text-surface-500 mt-1">{stat.label}</div>
                </div>
              ))}
            </motion.div>
          </div>
        </section>

        {/* Features Section */}
        <section id="features" className="px-6 py-20 bg-surface-900/50">
          <div className="max-w-7xl mx-auto">
            <div className="text-center mb-16">
              <h2 className="text-3xl md:text-4xl font-bold text-surface-100 mb-4">
                Powerful Features
              </h2>
              <p className="text-surface-400 max-w-2xl mx-auto">
                Everything you need to manage your inbox intelligently
              </p>
            </div>
            
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
              {[
                {
                  icon: Sparkles,
                  title: 'Smart Classification',
                  description: 'AI-powered categorization of emails into spam, urgent, meetings, tasks, and more.',
                  color: 'primary',
                },
                {
                  icon: Bot,
                  title: 'Auto-Reply Generation',
                  description: 'Generate contextual replies that match your writing style using advanced NLP.',
                  color: 'accent',
                },
                {
                  icon: Zap,
                  title: 'Intelligent Automation',
                  description: 'Create rules to automatically process emails based on your preferences.',
                  color: 'primary',
                },
                {
                  icon: Shield,
                  title: 'Privacy First',
                  description: 'Your emails are processed securely with enterprise-grade encryption.',
                  color: 'accent',
                },
                {
                  icon: Mail,
                  title: 'Calendar Integration',
                  description: 'Automatically schedule meetings from email requests with one click.',
                  color: 'primary',
                },
                {
                  icon: ChevronRight,
                  title: 'Action Timeline',
                  description: 'Track all agent actions with full audit logs and rollback capability.',
                  color: 'accent',
                },
              ].map((feature, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, y: 20 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.5, delay: i * 0.1 }}
                  viewport={{ once: true }}
                  className="glass-card p-6 hover:border-surface-600/50 transition-all duration-300"
                >
                  <div className={`p-3 rounded-xl w-fit mb-4 ${
                    feature.color === 'primary' 
                      ? 'bg-primary-500/20 text-primary-400' 
                      : 'bg-accent-500/20 text-accent-400'
                  }`}>
                    <feature.icon className="w-6 h-6" />
                  </div>
                  <h3 className="text-xl font-semibold text-surface-100 mb-2">
                    {feature.title}
                  </h3>
                  <p className="text-surface-400">
                    {feature.description}
                  </p>
                </motion.div>
              ))}
            </div>
          </div>
        </section>

        {/* CTA Section */}
        <section className="px-6 py-20">
          <div className="max-w-4xl mx-auto text-center">
            <div className="glass-card p-12 gradient-border">
              <h2 className="text-3xl md:text-4xl font-bold text-surface-100 mb-4">
                Ready to Transform Your Inbox?
              </h2>
              <p className="text-surface-400 mb-8 max-w-2xl mx-auto">
                Join thousands of professionals who save hours every week with intelligent email automation.
              </p>
              <Link href="/login" className="btn-primary text-lg px-8 py-3 inline-flex items-center gap-2">
                Get Started Free
                <ChevronRight className="w-5 h-5" />
              </Link>
            </div>
          </div>
        </section>

        {/* Footer */}
        <footer className="px-6 py-8 border-t border-surface-800">
          <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
            <div className="flex items-center gap-2">
              <div className="p-2 bg-gradient-to-br from-primary-500 to-accent-500 rounded-xl">
                <Mail className="w-5 h-5 text-white" />
              </div>
              <span className="font-semibold text-surface-300">Email Agent</span>
            </div>
            <p className="text-surface-500 text-sm">
              © 2024 Email Agent. AI-Powered Email Intelligence.
            </p>
          </div>
        </footer>
      </div>
    </main>
  )
}

