'use client'

import { useEffect, useRef, useCallback } from 'react'

export default function StarfieldBackground() {
  const canvasRef = useRef(null)
  const animationRef = useRef(null)
  const starsRef = useRef([])
  const mouseRef = useRef({ x: 0, y: 0 })

  const initStars = useCallback((width, height) => {
    const stars = []
    const numStars = 300
    for (let i = 0; i < numStars; i++) {
      stars.push({
        x: Math.random() * width,
        y: Math.random() * height,
        radius: Math.random() * 1.5 + 0.2,
        vx: (Math.random() - 0.5) * 0.3,
        vy: (Math.random() - 0.5) * 0.3,
        opacity: Math.random() * 0.8 + 0.2,
        color: Math.random() > 0.7 ? 'cyan' : Math.random() > 0.5 ? 'violet' : 'white',
        pulseSpeed: Math.random() * 0.02 + 0.005,
        pulsePhase: Math.random() * Math.PI * 2
      })
    }
    starsRef.current = stars
  }, [])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext('2d')
    let width = window.innerWidth
    let height = window.innerHeight
    canvas.width = width
    canvas.height = height

    initStars(width, height)

    const getStarColor = (color, opacity) => {
      switch (color) {
        case 'cyan': return `rgba(0, 217, 255, ${opacity})`
        case 'violet': return `rgba(180, 0, 255, ${opacity})`
        default: return `rgba(200, 210, 255, ${opacity})`
      }
    }

    let time = 0
    const animate = () => {
      time += 0.01
      ctx.fillStyle = 'rgba(5, 5, 5, 0.15)'
      ctx.fillRect(0, 0, width, height)

      starsRef.current.forEach(star => {
        star.x += star.vx
        star.y += star.vy

        if (star.x < 0) star.x = width
        if (star.x > width) star.x = 0
        if (star.y < 0) star.y = height
        if (star.y > height) star.y = 0

        const pulse = Math.sin(time * star.pulseSpeed * 60 + star.pulsePhase) * 0.3 + 0.7
        const finalOpacity = star.opacity * pulse

        // Draw glow
        if (star.radius > 1) {
          const gradient = ctx.createRadialGradient(star.x, star.y, 0, star.x, star.y, star.radius * 4)
          gradient.addColorStop(0, getStarColor(star.color, finalOpacity * 0.3))
          gradient.addColorStop(1, 'transparent')
          ctx.fillStyle = gradient
          ctx.beginPath()
          ctx.arc(star.x, star.y, star.radius * 4, 0, Math.PI * 2)
          ctx.fill()
        }

        // Draw star
        ctx.beginPath()
        ctx.arc(star.x, star.y, star.radius, 0, Math.PI * 2)
        ctx.fillStyle = getStarColor(star.color, finalOpacity)
        ctx.fill()
      })

      // Subtle connection lines for nearby stars
      for (let i = 0; i < starsRef.current.length; i++) {
        for (let j = i + 1; j < starsRef.current.length; j++) {
          const dx = starsRef.current[i].x - starsRef.current[j].x
          const dy = starsRef.current[i].y - starsRef.current[j].y
          const dist = Math.sqrt(dx * dx + dy * dy)
          if (dist < 80) {
            ctx.beginPath()
            ctx.moveTo(starsRef.current[i].x, starsRef.current[i].y)
            ctx.lineTo(starsRef.current[j].x, starsRef.current[j].y)
            ctx.strokeStyle = `rgba(0, 217, 255, ${0.05 * (1 - dist / 80)})`
            ctx.lineWidth = 0.5
            ctx.stroke()
          }
        }
      }

      animationRef.current = requestAnimationFrame(animate)
    }

    animate()

    const handleResize = () => {
      width = window.innerWidth
      height = window.innerHeight
      canvas.width = width
      canvas.height = height
      initStars(width, height)
    }

    window.addEventListener('resize', handleResize)
    return () => {
      window.removeEventListener('resize', handleResize)
      if (animationRef.current) cancelAnimationFrame(animationRef.current)
    }
  }, [initStars])

  return (
    <canvas
      ref={canvasRef}
      className="fixed inset-0 z-0 pointer-events-none"
      style={{ background: 'linear-gradient(135deg, #050505 0%, #0a0a1a 50%, #050510 100%)' }}
    />
  )
}
