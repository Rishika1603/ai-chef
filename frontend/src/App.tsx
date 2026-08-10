import Navbar from './components/Navbar'
import Hero from './components/Hero'
import Marquee from './components/Marquee'
import Pipeline from './components/Pipeline'
import Planner from './components/Planner'
import Pantry from './components/Pantry'
import Footer from './components/Footer'

const NOISE =
  'url("data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 width=%22120%22 height=%22120%22%3E%3Cfilter id=%22n%22%3E%3CfeTurbulence type=%22fractalNoise%22 baseFrequency=%220.9%22 numOctaves=%222%22/%3E%3C/filter%3E%3Crect width=%22120%22 height=%22120%22 filter=%22url(%23n)%22 opacity=%220.5%22/%3E%3C/svg%3E")'

export default function App() {
  return (
    <div id="top" className="relative min-h-screen overflow-x-clip">
      {/* Ambient background: gradient base + drifting aurora orbs + grain */}
      <div className="pointer-events-none fixed inset-0 -z-10">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_80%_60%_at_50%_-10%,#1d1733_0%,#0b0910_60%)]" />
        <div className="orb animate-drift -left-40 -top-40 h-[42rem] w-[42rem] bg-flame/25" />
        <div className="orb animate-drift-2 -right-48 top-1/3 h-[38rem] w-[38rem] bg-grape/25" />
        <div className="orb animate-drift bottom-[-10rem] left-1/3 h-[36rem] w-[36rem] bg-rose/15" />
        <div
          className="absolute inset-0 opacity-[0.05]"
          style={{ backgroundImage: NOISE }}
        />
      </div>

      <Navbar />
      <main>
        <Hero />
        <Marquee />
        <Pipeline />
        <Planner />
        <Pantry />
      </main>
      <Footer />
    </div>
  )
}
