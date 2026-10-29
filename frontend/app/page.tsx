"use client";

import Link from "next/link";
import { Mic, Target, AlertTriangle, Lightbulb, BookOpen, ArrowRight, CheckCircle, Play, HelpCircle } from "lucide-react";

export default function LandingPage() {

  return (
    <div className="min-h-screen bg-background">
      {/* Navigation Bar */}
      <nav className="sticky top-0 z-50 border-b border-emerald-100 bg-white/90 shadow-sm backdrop-blur-xl">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center">
              <Mic className="h-8 w-8 text-primary-dark" />
              <span className="ml-2 text-xl font-bold text-text-primary">KitaBicara</span>
            </div>
            <div className="hidden md:flex space-x-8">
              <Link href="/" className="font-medium text-text-secondary transition-colors hover:text-primary-dark">
                Home
              </Link>
              <Link href="#features" className="font-medium text-text-secondary transition-colors hover:text-primary-dark">
                Features
              </Link>
              <Link href="#how-it-works" className="font-medium text-text-secondary transition-colors hover:text-primary-dark">
                How It Works
              </Link>
              <Link href="#about" className="font-medium text-text-secondary transition-colors hover:text-primary-dark">
                About Us
              </Link>
            </div>
            <div className="flex space-x-4">
              <Link
                href="/auth"
                className="px-4 py-2 text-text-primary hover:text-primary-dark transition-colors"
              >
                Log In
              </Link>
              <Link
                href="/auth"
                className="rounded-xl bg-gradient-to-r from-primary-dark to-teal-500 px-4 py-2 font-semibold text-white shadow-md shadow-primary-dark/20 transition hover:-translate-y-0.5 hover:shadow-lg"
              >
                Get Started
              </Link>
            </div>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="bg-gradient-to-br from-emerald-100 via-background to-cyan-50 py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center">
            <h1 className="mb-6 text-4xl font-extrabold tracking-tight text-text-primary md:text-6xl">
              Better Pronunciation, Greater Confidence.
            </h1>
            <p className="text-xl text-text-secondary mb-8 max-w-3xl mx-auto">
              KitaBicara helps non-Malay students at Universiti Utara Malaysia identify Malay pronunciation errors through voice recording, speech analysis, and learning feedback.
            </p>
            <div className="flex justify-center space-x-4">
              <Link
                href="/chats"
                className="flex items-center rounded-xl bg-gradient-to-r from-primary-dark to-teal-500 px-8 py-3 font-semibold text-white shadow-lg shadow-primary-dark/20 transition hover:-translate-y-0.5 hover:shadow-xl"
              >
                <Play className="mr-2 h-5 w-5" />
                Start Pronunciation Test
              </Link>
              <Link
                href="#how-it-works"
                className="flex items-center rounded-xl border border-primary-dark/25 bg-white/80 px-8 py-3 font-semibold text-primary-dark shadow-sm transition hover:-translate-y-0.5 hover:border-primary-dark hover:bg-white"
              >
                <HelpCircle className="mr-2 h-5 w-5" />
                Learn How It Works
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="py-20 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl font-bold text-center text-text-primary mb-12">
            Key KitaBicara Features
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            <FeatureCard
              icon={<Mic className="h-8 w-8" />}
              title="Audio Recording"
              description="Easily record Malay word pronunciations using your device microphone."
            />
            <FeatureCard
              icon={<Target className="h-8 w-8" />}
              title="Word Selection"
              description="Choose words from the target-word list for pronunciation practice."
            />
            <FeatureCard
              icon={<AlertTriangle className="h-8 w-8" />}
              title="Pronunciation Error Detection"
              description="The system analyzes pronunciation differences using supported methods."
            />
            <FeatureCard
              icon={<CheckCircle className="h-8 w-8" />}
              title="Correct Pronunciation Examples"
              description="Get a reference for correct pronunciation when available."
            />
            <FeatureCard
              icon={<Lightbulb className="h-8 w-8" />}
              title="Learning Feedback"
              description="Receive explanations and suggestions to improve your pronunciation."
            />
            <FeatureCard
              icon={<BookOpen className="h-8 w-8" />}
              title="Practice History"
              description="Review your recordings and pronunciation progress over time."
            />
          </div>
        </div>
      </section>

      {/* How It Works Section */}
      <section id="how-it-works" className="py-20 bg-background">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl font-bold text-center text-text-primary mb-12">
            How It Works
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-8">
            <StepCard
              step="1"
              title="Choose a Word"
              description="Choose a Malay word from the target-word list."
            />
            <StepCard
              step="2"
              title="Record Your Pronunciation"
              description="Record the word using your device microphone."
            />
            <StepCard
              step="3"
              title="Analyze the Recording"
              description="The system will automatically analyze your voice recording."
            />
            <StepCard
              step="4"
              title="View Results"
              description="Review the analysis and receive feedback for improvement."
            />
          </div>
        </div>
      </section>

      {/* About Section */}
      <section id="about" className="py-20 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="max-w-3xl mx-auto text-center">
            <h2 className="text-3xl font-bold text-text-primary mb-6">
              About KitaBicara
            </h2>
            <p className="text-lg text-text-secondary mb-4">
              KitaBicara is a Malay pronunciation error detection system developed to help non-Malay students at Universiti Utara Malaysia (UUM) improve their Malay pronunciation.
            </p>
            <p className="text-lg text-text-secondary mb-4">
              Using speech recognition and pronunciation analysis, the system provides personalized feedback to help users identify and correct pronunciation errors.
            </p>
            <p className="text-lg text-text-secondary">
              Our goal is to help students communicate confidently in Malay through effective, ongoing pronunciation practice.
            </p>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-primary-dark text-white py-12">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
            <div>
              <div className="flex items-center mb-4">
                <Mic className="h-8 w-8" />
                <span className="ml-2 text-xl font-bold">KitaBicara</span>
              </div>
              <p className="text-secondary-light">
                Check Pronunciation, Build Confidence
              </p>
            </div>
            <div>
              <h3 className="font-semibold mb-4">About KitaBicara</h3>
              <ul className="space-y-2 text-secondary-light">
                <li>Project Objectives</li>
                <li>Target Users</li>
                <li>System Benefits</li>
              </ul>
            </div>
            <div>
              <h3 className="font-semibold mb-4">System Features</h3>
              <ul className="space-y-2 text-secondary-light">
                <li>Audio Recording</li>
                <li>Error Detection</li>
                <li>Learning Feedback</li>
              </ul>
            </div>
            <div>
              <h3 className="font-semibold mb-4">Help & Support</h3>
              <ul className="space-y-2 text-secondary-light">
                <li>User Guide</li>
                <li>Frequently Asked Questions</li>
                <li>Contact Support</li>
              </ul>
            </div>
          </div>
          <div className="border-t border-primary-light mt-8 pt-8 text-center text-secondary-light">
            <p>&copy; 2026 KitaBicara. All rights reserved.</p>
            <p className="mt-2 text-sm">Final Year Project - Universiti Utara Malaysia</p>
          </div>
        </div>
      </footer>
    </div>
  );
}

function FeatureCard({ icon, title, description }: { icon: React.ReactNode; title: string; description: string }) {
  return (
    <div className="bg-background p-6 rounded-lg shadow-md hover:shadow-lg transition-shadow">
      <div className="text-primary-dark mb-4">{icon}</div>
      <h3 className="text-xl font-semibold text-text-primary mb-2">{title}</h3>
      <p className="text-text-secondary">{description}</p>
    </div>
  );
}

function StepCard({ step, title, description }: { step: string; title: string; description: string }) {
  return (
    <div className="text-center">
      <div className="w-16 h-16 bg-primary-dark text-white rounded-full flex items-center justify-center text-2xl font-bold mx-auto mb-4">
        {step}
      </div>
      <h3 className="text-xl font-semibold text-text-primary mb-2">{title}</h3>
      <p className="text-text-secondary">{description}</p>
    </div>
  );
}
