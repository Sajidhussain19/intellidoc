import { useState, useEffect, useRef } from 'react'
import { login, signup } from '../api/client'

// Animated particle canvas
function ParticleField() {
    const canvasRef = useRef()
    useEffect(() => {
        const canvas = canvasRef.current
        const ctx = canvas.getContext('2d')
        let W = canvas.width = window.innerWidth
        let H = canvas.height = window.innerHeight
        let particles = []
        let animId

        const resize = () => {
            W = canvas.width = window.innerWidth
            H = canvas.height = window.innerHeight
        }
        window.addEventListener('resize', resize)

        for (let i = 0; i < 80; i++) {
            particles.push({
                x: Math.random() * W, y: Math.random() * H,
                r: Math.random() * 1.5 + 0.3,
                vx: (Math.random() - 0.5) * 0.3,
                vy: (Math.random() - 0.5) * 0.3,
                o: Math.random() * 0.5 + 0.1
            })
        }

        const draw = () => {
            ctx.clearRect(0, 0, W, H)
            particles.forEach(p => {
                p.x += p.vx; p.y += p.vy
                if (p.x < 0) p.x = W
                if (p.x > W) p.x = 0
                if (p.y < 0) p.y = H
                if (p.y > H) p.y = 0
                ctx.beginPath()
                ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2)
                ctx.fillStyle = `rgba(108,99,255,${p.o})`
                ctx.fill()
            })
            // Draw connections
            particles.forEach((a, i) => {
                particles.slice(i + 1).forEach(b => {
                    const d = Math.hypot(a.x - b.x, a.y - b.y)
                    if (d < 120) {
                        ctx.beginPath()
                        ctx.moveTo(a.x, a.y)
                        ctx.lineTo(b.x, b.y)
                        ctx.strokeStyle = `rgba(108,99,255,${0.08 * (1 - d / 120)})`
                        ctx.lineWidth = 0.5
                        ctx.stroke()
                    }
                })
            })
            animId = requestAnimationFrame(draw)
        }
        draw()
        return () => {
            cancelAnimationFrame(animId)
            window.removeEventListener('resize', resize)
        }
    }, [])
    return (
        <canvas ref={canvasRef} style={{
            position: 'fixed', inset: 0, zIndex: 0, pointerEvents: 'none'
        }} />
    )
}

function AuthModal({ onLogin }) {
    const [tab, setTab] = useState('login')
    const [form, setForm] = useState({ email: '', password: '', username: '' })
    const [error, setError] = useState('')
    const [loading, setLoading] = useState(false)
    const handle = e => setForm({ ...form, [e.target.name]: e.target.value })

    const submit = async () => {
        setError(''); setLoading(true)
        try {
            const fn = tab === 'login' ? login : signup
            const payload = tab === 'login'
                ? { email: form.email, password: form.password }
                : { email: form.email, password: form.password, username: form.username }
            const { data } = await fn(payload)
            localStorage.setItem('token', data.access_token)
            localStorage.setItem('user', JSON.stringify(data))
            onLogin(data)
        } catch (err) {
            setError(err.response?.data?.detail || 'Something went wrong')
        }
        setLoading(false)
    }

    return (
        <div style={{
            background: 'rgba(10,10,15,0.92)',
            backdropFilter: 'blur(24px)',
            border: '1px solid rgba(255,255,255,0.08)',
            borderRadius: 20,
            padding: '32px 28px',
            width: 380,
            boxShadow: '0 40px 100px rgba(0,0,0,0.8), 0 0 0 1px rgba(108,99,255,0.1)',
        }}>
            <div style={{ marginBottom: 24 }}>
                <h3 style={{
                    fontSize: 20, fontWeight: 700, color: '#eeeef5',
                    letterSpacing: '-0.5px', marginBottom: 4
                }}>
                    {tab === 'login' ? 'Welcome back' : 'Get started free'}
                </h3>
                <p style={{ fontSize: 13, color: '#7c7c96' }}>
                    {tab === 'login' ? 'Sign in to your Intellidoc account' : 'Create your account in seconds'}
                </p>
            </div>

            {/* Tabs */}
            <div style={{
                display: 'flex', gap: 3, marginBottom: 22,
                background: 'rgba(255,255,255,0.04)', borderRadius: 10, padding: 3
            }}>
                {[['login', 'Sign in'], ['signup', 'Sign up']].map(([t, l]) => (
                    <button key={t} onClick={() => { setTab(t); setError('') }}
                        style={{
                            flex: 1, padding: '7px 0', borderRadius: 8, border: 'none',
                            cursor: 'pointer', fontSize: 12, fontWeight: 600,
                            fontFamily: 'Geist, sans-serif', transition: 'all .2s',
                            background: tab === t ? 'rgba(255,255,255,0.08)' : 'transparent',
                            color: tab === t ? '#eeeef5' : '#3a3a50',
                            boxShadow: tab === t ? '0 1px 4px rgba(0,0,0,0.3)' : 'none'
                        }}>{l}</button>
                ))}
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                {tab === 'signup' && (
                    <AuthInput label="Username" name="username" value={form.username}
                        onChange={handle} placeholder="your_handle" />
                )}
                <AuthInput label="Email" name="email" type="email" value={form.email}
                    onChange={handle} placeholder="you@company.com" />
                <AuthInput label="Password" name="password" type="password" value={form.password}
                    onChange={handle} placeholder="••••••••"
                    onKeyDown={e => e.key === 'Enter' && submit()} />

                {error && (
                    <div style={{
                        padding: '9px 12px', borderRadius: 8, fontSize: 12,
                        background: 'rgba(244,63,94,0.08)', border: '1px solid rgba(244,63,94,0.2)',
                        color: '#f43f5e'
                    }}>{error}</div>
                )}

                <button onClick={submit} disabled={loading}
                    style={{
                        width: '100%', padding: '12px 0', marginTop: 2,
                        borderRadius: 10, border: 'none',
                        cursor: loading ? 'wait' : 'pointer',
                        background: loading
                            ? 'rgba(255,255,255,0.06)'
                            : 'linear-gradient(135deg, #6c63ff 0%, #9d94ff 100%)',
                        color: loading ? '#3a3a50' : 'white',
                        fontSize: 14, fontWeight: 600, fontFamily: 'Geist, sans-serif',
                        transition: 'all .2s',
                        boxShadow: loading ? 'none' : '0 4px 24px rgba(108,99,255,0.35)',
                        opacity: loading ? 0.6 : 1
                    }}>
                    {loading ? 'Please wait...' : tab === 'login' ? 'Sign in →' : 'Create account →'}
                </button>
            </div>
        </div>
    )
}

function AuthInput({ label, name, type = 'text', value, onChange, placeholder, onKeyDown }) {
    const [focused, setFocused] = useState(false)
    return (
        <div>
            <label style={{
                display: 'block', fontSize: 10, fontWeight: 600,
                color: '#3a3a50', letterSpacing: '.08em',
                textTransform: 'uppercase', marginBottom: 7
            }}>{label}</label>
            <input
                name={name} type={type} value={value}
                onChange={onChange} placeholder={placeholder} onKeyDown={onKeyDown}
                onFocus={() => setFocused(true)} onBlur={() => setFocused(false)}
                style={{
                    width: '100%', padding: '11px 14px',
                    background: focused ? 'rgba(255,255,255,0.06)' : 'rgba(255,255,255,0.03)',
                    border: `1px solid ${focused ? 'rgba(108,99,255,0.5)' : 'rgba(255,255,255,0.07)'}`,
                    borderRadius: 10, color: '#eeeef5', fontSize: 14,
                    fontFamily: 'Geist, sans-serif', outline: 'none',
                    transition: 'all .2s',
                    boxShadow: focused ? '0 0 0 3px rgba(108,99,255,0.12)' : 'none'
                }}
            />
        </div>
    )
}

// Animated counter
function Counter({ target, suffix = '' }) {
    const [val, setVal] = useState(0)
    useEffect(() => {
        let start = 0
        const step = target / 60
        const t = setInterval(() => {
            start += step
            if (start >= target) { setVal(target); clearInterval(t) }
            else setVal(Math.floor(start))
        }, 16)
        return () => clearInterval(t)
    }, [target])
    return <>{val.toLocaleString()}{suffix}</>
}

export default function Login({ onLogin }) {
    const [showAuth, setShowAuth] = useState(false)
    const [authTab, setAuthTab] = useState('login')

    const openAuth = (tab = 'login') => { setAuthTab(tab); setShowAuth(true) }

    return (
        <div style={{
            minHeight: '100vh', background: '#060608',
            fontFamily: 'Geist, sans-serif',
            overflowX: 'hidden', overflowY: 'auto',
            position: 'relative'
        }}>
            <ParticleField />

            {/* Grid overlay */}
            <div style={{
                position: 'fixed', inset: 0, zIndex: 0,
                backgroundImage: `
          linear-gradient(rgba(255,255,255,0.03) 1px, transparent 1px),
          linear-gradient(90deg, rgba(255,255,255,0.03) 1px, transparent 1px)
        `,
                backgroundSize: '60px 60px',
                pointerEvents: 'none'
            }} />

            {/* Gradient meshes */}
            <div style={{
                position: 'fixed', width: 800, height: 800,
                borderRadius: '50%', top: -300, left: -200, zIndex: 0,
                background: 'radial-gradient(circle, rgba(108,99,255,0.12) 0%, transparent 65%)',
                pointerEvents: 'none', filter: 'blur(40px)'
            }} />
            <div style={{
                position: 'fixed', width: 600, height: 600,
                borderRadius: '50%', bottom: -200, right: -100, zIndex: 0,
                background: 'radial-gradient(circle, rgba(34,211,160,0.08) 0%, transparent 65%)',
                pointerEvents: 'none', filter: 'blur(60px)'
            }} />
            <div style={{
                position: 'fixed', width: 400, height: 400,
                borderRadius: '50%', top: '40%', right: '20%', zIndex: 0,
                background: 'radial-gradient(circle, rgba(157,148,255,0.06) 0%, transparent 65%)',
                pointerEvents: 'none', filter: 'blur(80px)'
            }} />

            {/* Content */}
            <div style={{ position: 'relative', zIndex: 1 }}>

                {/* NAV */}
                <nav style={{
                    position: 'fixed', top: 0, left: 0, right: 0, zIndex: 100,
                    padding: '18px 48px',
                    display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                    background: 'rgba(6,6,8,0.7)', backdropFilter: 'blur(20px)',
                    borderBottom: '1px solid rgba(255,255,255,0.04)'
                }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                        <div style={{
                            width: 32, height: 32, borderRadius: 9,
                            background: 'linear-gradient(135deg, #6c63ff, #9d94ff)',
                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                            boxShadow: '0 0 20px rgba(108,99,255,0.4)'
                        }}>
                            <svg width="16" height="16" viewBox="0 0 24 24" fill="none">
                                <path d="M9 12h6M9 16h4M5 3h14a2 2 0 012 2v14a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2z"
                                    stroke="white" strokeWidth="2.2" strokeLinecap="round" />
                            </svg>
                        </div>
                        <span style={{
                            fontSize: 18, fontWeight: 700, color: '#eeeef5',
                            letterSpacing: '-0.3px', fontFamily: 'Instrument Serif, serif',
                            fontStyle: 'italic'
                        }}>Intellidoc</span>
                    </div>

                    <div style={{ display: 'flex', alignItems: 'center', gap: 32 }}>
                        {['Features', 'How it works', 'Pricing'].map(item => (
                            <span key={item} style={{
                                fontSize: 13, color: '#7c7c96', cursor: 'pointer',
                                transition: 'color .2s'
                            }}
                                onMouseEnter={e => e.target.style.color = '#eeeef5'}
                                onMouseLeave={e => e.target.style.color = '#7c7c96'}
                            >{item}</span>
                        ))}
                    </div>

                    <div style={{ display: 'flex', gap: 10 }}>
                        <button onClick={() => openAuth('login')}
                            style={{
                                padding: '8px 18px', borderRadius: 9,
                                border: '1px solid rgba(255,255,255,0.08)',
                                background: 'transparent', color: '#eeeef5',
                                fontSize: 13, fontWeight: 500, cursor: 'pointer',
                                fontFamily: 'Geist, sans-serif', transition: 'all .2s'
                            }}
                            onMouseEnter={e => e.currentTarget.style.borderColor = 'rgba(255,255,255,0.15)'}
                            onMouseLeave={e => e.currentTarget.style.borderColor = 'rgba(255,255,255,0.08)'}
                        >Sign in</button>
                        <button onClick={() => openAuth('signup')}
                            style={{
                                padding: '8px 18px', borderRadius: 9,
                                border: 'none',
                                background: 'linear-gradient(135deg, #6c63ff, #9d94ff)',
                                color: 'white', fontSize: 13, fontWeight: 600,
                                cursor: 'pointer', fontFamily: 'Geist, sans-serif',
                                boxShadow: '0 2px 16px rgba(108,99,255,0.3)', transition: 'all .2s'
                            }}
                        >Get started free</button>
                    </div>
                </nav>

                {/* HERO */}
                <section style={{
                    minHeight: '100vh', display: 'flex', alignItems: 'center',
                    justifyContent: 'center', padding: '120px 48px 80px',
                    textAlign: 'center'
                }}>
                    <div style={{ maxWidth: 900 }}>

                        {/* Badge */}
                        <div style={{
                            display: 'inline-flex', alignItems: 'center', gap: 8,
                            padding: '6px 14px 6px 8px', borderRadius: 99,
                            background: 'rgba(108,99,255,0.1)',
                            border: '1px solid rgba(108,99,255,0.2)',
                            marginBottom: 36, cursor: 'pointer'
                        }}>
                            <div style={{
                                background: 'linear-gradient(135deg, #6c63ff, #9d94ff)',
                                borderRadius: 99, padding: '2px 8px',
                                fontSize: 10, fontWeight: 700, color: 'white', letterSpacing: '.04em'
                            }}>NEW</div>
                            <span style={{ fontSize: 12, color: '#9d94ff' }}>
                                Powered by GPT-4o with RAG retrieval
                            </span>
                            <span style={{ color: '#6c63ff', fontSize: 12 }}>→</span>
                        </div>

                        {/* Headline */}
                        <h1 style={{
                            fontSize: 'clamp(48px, 8vw, 96px)',
                            fontWeight: 800, letterSpacing: '-3px',
                            lineHeight: 1.0, marginBottom: 28, color: '#eeeef5'
                        }}>
                            Your documents,{' '}
                            <br />
                            <span style={{
                                fontFamily: 'Instrument Serif, serif',
                                fontStyle: 'italic', fontWeight: 400,
                                background: 'linear-gradient(135deg, #6c63ff 0%, #9d94ff 50%, #22d3a0 100%)',
                                WebkitBackgroundClip: 'text', WebkitTextFillColor: 'transparent',
                                backgroundClip: 'text'
                            }}>
                                intelligently answered
                            </span>
                        </h1>

                        <p style={{
                            fontSize: 'clamp(16px, 2vw, 20px)', color: '#7c7c96',
                            fontWeight: 300, lineHeight: 1.6, maxWidth: 560,
                            margin: '0 auto 48px'
                        }}>
                            Upload any PDF or Word document. Ask questions in plain English.
                            Get expert answers with exact page citations in under 5 seconds.
                        </p>

                        {/* CTA buttons */}
                        <div style={{ display: 'flex', gap: 14, justifyContent: 'center', flexWrap: 'wrap', marginBottom: 64 }}>
                            <button onClick={() => openAuth('signup')}
                                style={{
                                    padding: '16px 36px', borderRadius: 14,
                                    border: 'none', cursor: 'pointer',
                                    background: 'linear-gradient(135deg, #6c63ff 0%, #9d94ff 100%)',
                                    color: 'white', fontSize: 16, fontWeight: 700,
                                    fontFamily: 'Geist, sans-serif',
                                    boxShadow: '0 8px 32px rgba(108,99,255,0.4)',
                                    transition: 'all .2s', letterSpacing: '-0.2px'
                                }}
                                onMouseEnter={e => e.currentTarget.style.transform = 'translateY(-2px)'}
                                onMouseLeave={e => e.currentTarget.style.transform = 'translateY(0)'}
                            >
                                Start for free →
                            </button>
                            <button onClick={() => openAuth('login')}
                                style={{
                                    padding: '16px 36px', borderRadius: 14,
                                    border: '1px solid rgba(255,255,255,0.08)',
                                    cursor: 'pointer',
                                    background: 'rgba(255,255,255,0.03)',
                                    backdropFilter: 'blur(12px)',
                                    color: '#eeeef5', fontSize: 16, fontWeight: 500,
                                    fontFamily: 'Geist, sans-serif', transition: 'all .2s'
                                }}
                                onMouseEnter={e => e.currentTarget.style.borderColor = 'rgba(255,255,255,0.15)'}
                                onMouseLeave={e => e.currentTarget.style.borderColor = 'rgba(255,255,255,0.08)'}
                            >
                                Sign in
                            </button>
                        </div>

                        {/* Stats */}
                        <div style={{
                            display: 'flex', gap: 1, justifyContent: 'center',
                            background: 'rgba(255,255,255,0.04)', borderRadius: 16,
                            border: '1px solid rgba(255,255,255,0.06)',
                            overflow: 'hidden', maxWidth: 500, margin: '0 auto'
                        }}>
                            {[
                                { val: 10000, suffix: '+', label: 'Documents processed' },
                                { val: 5, suffix: 's', label: 'Average response time' },
                                { val: 99, suffix: '%', label: 'Citation accuracy' },
                            ].map((s, i) => (
                                <div key={i} style={{
                                    flex: 1, padding: '20px 16px', textAlign: 'center',
                                    borderRight: i < 2 ? '1px solid rgba(255,255,255,0.04)' : 'none'
                                }}>
                                    <div style={{
                                        fontSize: 28, fontWeight: 800, color: '#eeeef5',
                                        letterSpacing: '-1px', lineHeight: 1
                                    }}>
                                        <Counter target={s.val} suffix={s.suffix} />
                                    </div>
                                    <div style={{ fontSize: 11, color: '#3a3a50', marginTop: 6, fontWeight: 400 }}>
                                        {s.label}
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                </section>

                {/* FEATURES */}
                <section style={{ padding: '80px 48px 100px' }}>
                    <div style={{ maxWidth: 1100, margin: '0 auto' }}>

                        <div style={{ textAlign: 'center', marginBottom: 64 }}>
                            <div style={{
                                display: 'inline-block', padding: '4px 12px', borderRadius: 99,
                                background: 'rgba(108,99,255,0.08)', border: '1px solid rgba(108,99,255,0.15)',
                                fontSize: 11, fontWeight: 600, color: '#9d94ff',
                                letterSpacing: '.06em', textTransform: 'uppercase', marginBottom: 20
                            }}>Features</div>
                            <h2 style={{
                                fontSize: 'clamp(32px, 5vw, 52px)', fontWeight: 800,
                                letterSpacing: '-2px', color: '#eeeef5', lineHeight: 1.1
                            }}>
                                Everything you need to{' '}
                                <span style={{
                                    fontFamily: 'Instrument Serif, serif',
                                    fontStyle: 'italic', fontWeight: 400, color: '#9d94ff'
                                }}>understand</span>
                                <br />any document
                            </h2>
                        </div>

                        {/* Feature grid */}
                        <div style={{
                            display: 'grid',
                            gridTemplateColumns: 'repeat(3, 1fr)',
                            gap: 16
                        }}>
                            {[
                                {
                                    icon: '⚡',
                                    title: 'Instant answers',
                                    desc: 'GPT-4o reads your document and returns precise answers in under 5 seconds, no matter the size.',
                                    accent: '#6c63ff'
                                },
                                {
                                    icon: '📍',
                                    title: 'Exact citations',
                                    desc: 'Every answer includes the exact page number so you can verify the source yourself.',
                                    accent: '#22d3a0'
                                },
                                {
                                    icon: '🧠',
                                    title: 'Conversation memory',
                                    desc: 'Follow-up questions understand context. Ask "explain that further" and it knows what "that" means.',
                                    accent: '#9d94ff'
                                },
                                {
                                    icon: '🌐',
                                    title: 'Web search fallback',
                                    desc: 'When the answer isn\'t in the document, Intellidoc searches the web automatically.',
                                    accent: '#38bdf8'
                                },
                                {
                                    icon: '🔒',
                                    title: 'Private & secure',
                                    desc: 'Each user has an isolated document library. Your documents are never shared.',
                                    accent: '#f59e0b'
                                },
                                {
                                    icon: '📄',
                                    title: 'PDF & Word support',
                                    desc: 'Works with any PDF or DOCX file up to 50MB. Technical manuals, contracts, research papers.',
                                    accent: '#f43f5e'
                                },
                            ].map((f, i) => (
                                <div key={i}
                                    style={{
                                        padding: '28px', borderRadius: 16,
                                        background: 'rgba(255,255,255,0.02)',
                                        border: '1px solid rgba(255,255,255,0.06)',
                                        transition: 'all .25s ease', cursor: 'default'
                                    }}
                                    onMouseEnter={e => {
                                        e.currentTarget.style.background = 'rgba(255,255,255,0.04)'
                                        e.currentTarget.style.borderColor = 'rgba(255,255,255,0.1)'
                                        e.currentTarget.style.transform = 'translateY(-4px)'
                                    }}
                                    onMouseLeave={e => {
                                        e.currentTarget.style.background = 'rgba(255,255,255,0.02)'
                                        e.currentTarget.style.borderColor = 'rgba(255,255,255,0.06)'
                                        e.currentTarget.style.transform = 'translateY(0)'
                                    }}
                                >
                                    <div style={{
                                        width: 44, height: 44, borderRadius: 12,
                                        background: `${f.accent}15`,
                                        border: `1px solid ${f.accent}25`,
                                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                                        fontSize: 20, marginBottom: 18
                                    }}>{f.icon}</div>
                                    <h3 style={{
                                        fontSize: 16, fontWeight: 700, color: '#eeeef5',
                                        marginBottom: 10, letterSpacing: '-0.3px'
                                    }}>{f.title}</h3>
                                    <p style={{
                                        fontSize: 13, color: '#7c7c96', lineHeight: 1.65, fontWeight: 300
                                    }}>{f.desc}</p>
                                </div>
                            ))}
                        </div>
                    </div>
                </section>

                {/* HOW IT WORKS */}
                <section style={{ padding: '40px 48px 100px' }}>
                    <div style={{ maxWidth: 800, margin: '0 auto', textAlign: 'center' }}>
                        <div style={{
                            display: 'inline-block', padding: '4px 12px', borderRadius: 99,
                            background: 'rgba(34,211,160,0.08)', border: '1px solid rgba(34,211,160,0.15)',
                            fontSize: 11, fontWeight: 600, color: '#22d3a0',
                            letterSpacing: '.06em', textTransform: 'uppercase', marginBottom: 20
                        }}>How it works</div>
                        <h2 style={{
                            fontSize: 'clamp(28px, 4vw, 44px)', fontWeight: 800,
                            letterSpacing: '-1.5px', color: '#eeeef5', marginBottom: 56, lineHeight: 1.1
                        }}>Three steps to intelligence</h2>

                        <div style={{ display: 'flex', gap: 0, position: 'relative' }}>
                            {/* Connector line */}
                            <div style={{
                                position: 'absolute', top: 28, left: '16%', right: '16%', height: 1,
                                background: 'linear-gradient(90deg, transparent, rgba(108,99,255,0.3), rgba(108,99,255,0.3), transparent)'
                            }} />

                            {[
                                { step: '01', title: 'Upload', desc: 'Drop any PDF or Word file. We parse and index it instantly.' },
                                { step: '02', title: 'Ask', desc: 'Type any question in plain English. No SQL, no search syntax.' },
                                { step: '03', title: 'Answer', desc: 'Get a precise answer with the exact page it came from.' },
                            ].map((s, i) => (
                                <div key={i} style={{ flex: 1, padding: '0 16px', textAlign: 'center' }}>
                                    <div style={{
                                        width: 56, height: 56, borderRadius: 16, margin: '0 auto 20px',
                                        background: 'rgba(108,99,255,0.1)',
                                        border: '1px solid rgba(108,99,255,0.2)',
                                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                                        fontSize: 13, fontWeight: 800, color: '#9d94ff',
                                        letterSpacing: '.04em', position: 'relative', zIndex: 1
                                    }}>{s.step}</div>
                                    <h4 style={{
                                        fontSize: 18, fontWeight: 700, color: '#eeeef5',
                                        marginBottom: 10, letterSpacing: '-0.3px'
                                    }}>{s.title}</h4>
                                    <p style={{ fontSize: 13, color: '#7c7c96', lineHeight: 1.65, fontWeight: 300 }}>
                                        {s.desc}
                                    </p>
                                </div>
                            ))}
                        </div>
                    </div>
                </section>

                {/* CTA SECTION */}
                <section style={{ padding: '40px 48px 120px' }}>
                    <div style={{
                        maxWidth: 700, margin: '0 auto', textAlign: 'center',
                        padding: '64px 48px',
                        background: 'rgba(108,99,255,0.06)',
                        border: '1px solid rgba(108,99,255,0.15)',
                        borderRadius: 24,
                        position: 'relative', overflow: 'hidden'
                    }}>
                        <div style={{
                            position: 'absolute', width: 300, height: 300, borderRadius: '50%',
                            top: -100, right: -100,
                            background: 'radial-gradient(circle, rgba(108,99,255,0.15) 0%, transparent 70%)',
                            pointerEvents: 'none'
                        }} />
                        <h2 style={{
                            fontSize: 'clamp(28px, 4vw, 44px)', fontWeight: 800,
                            letterSpacing: '-1.5px', color: '#eeeef5', marginBottom: 16, lineHeight: 1.1
                        }}>
                            Ready to unlock your{' '}
                            <span style={{
                                fontFamily: 'Instrument Serif, serif',
                                fontStyle: 'italic', fontWeight: 400, color: '#9d94ff'
                            }}>documents?</span>
                        </h2>
                        <p style={{
                            fontSize: 16, color: '#7c7c96', fontWeight: 300,
                            lineHeight: 1.6, maxWidth: 440, margin: '0 auto 36px'
                        }}>
                            Join thousands of professionals who use Intellidoc to extract insights from documents instantly.
                        </p>
                        <button onClick={() => openAuth('signup')}
                            style={{
                                padding: '16px 40px', borderRadius: 14,
                                border: 'none', cursor: 'pointer',
                                background: 'linear-gradient(135deg, #6c63ff 0%, #9d94ff 100%)',
                                color: 'white', fontSize: 16, fontWeight: 700,
                                fontFamily: 'Geist, sans-serif',
                                boxShadow: '0 8px 32px rgba(108,99,255,0.4)',
                                transition: 'all .2s'
                            }}
                            onMouseEnter={e => e.currentTarget.style.transform = 'translateY(-2px)'}
                            onMouseLeave={e => e.currentTarget.style.transform = 'translateY(0)'}
                        >
                            Get started for free →
                        </button>
                    </div>
                </section>

                {/* Footer */}
                <footer style={{
                    padding: '24px 48px',
                    borderTop: '1px solid rgba(255,255,255,0.04)',
                    display: 'flex', alignItems: 'center', justifyContent: 'space-between'
                }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <div style={{
                            width: 22, height: 22, borderRadius: 6,
                            background: 'linear-gradient(135deg, #6c63ff, #9d94ff)',
                            display: 'flex', alignItems: 'center', justifyContent: 'center'
                        }}>
                            <svg width="11" height="11" viewBox="0 0 24 24" fill="none">
                                <path d="M9 12h6M9 16h4M5 3h14a2 2 0 012 2v14a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2z"
                                    stroke="white" strokeWidth="2.5" strokeLinecap="round" />
                            </svg>
                        </div>
                        <span style={{ fontSize: 13, color: '#3a3a50' }}>
                            © 2026 Intellidoc. All rights reserved.
                        </span>
                    </div>
                    <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
                        <div style={{
                            width: 6, height: 6, borderRadius: '50%',
                            background: '#22d3a0', boxShadow: '0 0 8px #22d3a0'
                        }} />
                        <span style={{ fontSize: 11, color: '#3a3a50' }}>All systems operational</span>
                    </div>
                </footer>
            </div>

            {/* AUTH MODAL OVERLAY */}
            {showAuth && (
                <div
                    onClick={e => e.target === e.currentTarget && setShowAuth(false)}
                    style={{
                        position: 'fixed', inset: 0, zIndex: 200,
                        background: 'rgba(0,0,0,0.7)', backdropFilter: 'blur(8px)',
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        padding: 24, animation: 'in .2s ease'
                    }}
                >
                    <div style={{ position: 'relative' }}>
                        <button onClick={() => setShowAuth(false)}
                            style={{
                                position: 'absolute', top: -12, right: -12, zIndex: 10,
                                width: 28, height: 28, borderRadius: '50%',
                                background: 'rgba(255,255,255,0.08)',
                                border: '1px solid rgba(255,255,255,0.1)',
                                color: '#eeeef5', fontSize: 14, cursor: 'pointer',
                                display: 'flex', alignItems: 'center', justifyContent: 'center',
                                fontFamily: 'Geist, sans-serif'
                            }}>×</button>
                        <AuthModal onLogin={onLogin} defaultTab={authTab} />
                    </div>
                </div>
            )}
        </div>
    )
}