import { useState, useRef, useEffect } from 'react'
import { askQuestion, getDocumentPersona } from '../api/client'

const CONF = {
    HIGH: { color: '#22d3a0', label: 'High confidence' },
    MEDIUM: { color: '#f59e0b', label: 'Medium confidence' },
    LOW: { color: '#f43f5e', label: 'Low confidence' },
    WEB: { color: '#38bdf8', label: 'Web search' },
}

const ACCENT_COLORS = {
    purple: { primary: '#6c63ff', glow: 'rgba(108,99,255,0.15)', light: 'rgba(108,99,255,0.08)' },
    blue: { primary: '#38bdf8', glow: 'rgba(56,189,248,0.15)', light: 'rgba(56,189,248,0.08)' },
    green: { primary: '#22d3a0', glow: 'rgba(34,211,160,0.15)', light: 'rgba(34,211,160,0.08)' },
    amber: { primary: '#f59e0b', glow: 'rgba(245,158,11,0.15)', light: 'rgba(245,158,11,0.08)' },
    red: { primary: '#f43f5e', glow: 'rgba(244,63,94,0.15)', light: 'rgba(244,63,94,0.08)' },
    cyan: { primary: '#06b6d4', glow: 'rgba(6,182,212,0.15)', light: 'rgba(6,182,212,0.08)' },
}

function UserBubble({ content, accent }) {
    return (
        <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 14 }}>
            <div style={{
                maxWidth: 520, padding: '11px 16px',
                background: `linear-gradient(135deg, ${accent.primary}cc, ${accent.primary}99)`,
                borderRadius: '16px 16px 4px 16px', fontSize: 14,
                color: 'white', lineHeight: 1.65,
                boxShadow: `0 4px 20px ${accent.glow}`
            }}>{content}</div>
        </div>
    )
}

function AiBubble({ content, confidence, sources }) {
    const c = CONF[confidence] || CONF.MEDIUM
    return (
        <div style={{ display: 'flex', justifyContent: 'flex-start', marginBottom: 20 }}>
            <div style={{ maxWidth: 680 }}>
                <div style={{
                    background: 'rgba(255,255,255,0.03)',
                    border: '1px solid rgba(255,255,255,0.07)',
                    borderRadius: '4px 16px 16px 16px',
                    padding: '13px 17px', marginBottom: 8
                }}>
                    <p style={{
                        fontSize: 14, color: '#eeeef5', lineHeight: 1.75,
                        whiteSpace: 'pre-wrap', margin: 0
                    }}>{content}</p>
                </div>
                <div style={{
                    display: 'flex', alignItems: 'center', gap: 10,
                    paddingLeft: 4, flexWrap: 'wrap'
                }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 5 }}>
                        <div style={{
                            width: 5, height: 5, borderRadius: '50%',
                            background: c.color, boxShadow: `0 0 5px ${c.color}`
                        }} />
                        <span style={{ fontSize: 10, color: '#3a3a50', letterSpacing: '.03em' }}>
                            {c.label}
                        </span>
                    </div>
                    {sources?.length > 0 && (
                        <div style={{ display: 'flex', gap: 5, flexWrap: 'wrap' }}>
                            {sources.map((s, i) =>
                                s.page ? (
                                    <span key={i} style={{
                                        fontSize: 10, color: '#9d94ff',
                                        background: 'rgba(108,99,255,0.08)',
                                        border: '1px solid rgba(108,99,255,0.15)',
                                        padding: '2px 8px', borderRadius: 20
                                    }}>p.{s.page}</span>
                                ) : s.url ? (
                                    <a key={i} href={s.url} target="_blank" rel="noreferrer"
                                        style={{
                                            fontSize: 10, color: '#38bdf8',
                                            background: 'rgba(56,189,248,0.06)',
                                            border: '1px solid rgba(56,189,248,0.15)',
                                            padding: '2px 8px', borderRadius: 20, textDecoration: 'none'
                                        }}>↗ {s.title?.slice(0, 20) || 'source'}</a>
                                ) : null
                            )}
                        </div>
                    )}
                </div>
            </div>
        </div>
    )
}

function Typing({ accent }) {
    return (
        <div style={{ display: 'flex', justifyContent: 'flex-start', marginBottom: 16 }}>
            <div style={{
                background: 'rgba(255,255,255,0.03)',
                border: '1px solid rgba(255,255,255,0.07)',
                borderRadius: '4px 16px 16px 16px',
                padding: '14px 18px', display: 'flex', gap: 5, alignItems: 'center'
            }}>
                {[0, 1, 2].map(i => (
                    <div key={i} style={{
                        width: 6, height: 6, borderRadius: '50%',
                        background: accent.primary,
                        animation: 'pulse 1.4s ease-in-out infinite',
                        animationDelay: `${i * 0.2}s`
                    }} />
                ))}
            </div>
        </div>
    )
}

function PersonaCard({ persona, accent, onQuestion }) {
    return (
        <div style={{
            maxWidth: 600, margin: '0 auto', padding: '48px 24px'
        }}>

            {/* Expert badge */}
            <div style={{
                display: 'inline-flex', alignItems: 'center', gap: 10,
                padding: '10px 16px 10px 10px',
                background: accent.light,
                border: `1px solid ${accent.primary}25`,
                borderRadius: 14, marginBottom: 28
            }}>
                <div style={{
                    width: 36, height: 36, borderRadius: 10,
                    background: `linear-gradient(135deg, ${accent.primary}99, ${accent.primary}55)`,
                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                    fontSize: 18
                }}>{persona.emoji}</div>
                <div>
                    <div style={{ fontSize: 13, fontWeight: 700, color: '#eeeef5' }}>
                        {persona.assistant_name}
                    </div>
                    <div style={{ fontSize: 11, color: '#7c7c96' }}>{persona.domain}</div>
                </div>
                <div style={{
                    marginLeft: 8, display: 'flex', alignItems: 'center', gap: 5
                }}>
                    <div style={{
                        width: 5, height: 5, borderRadius: '50%',
                        background: '#22d3a0', boxShadow: '0 0 5px #22d3a0'
                    }} />
                    <span style={{ fontSize: 10, color: '#22d3a0' }}>Ready</span>
                </div>
            </div>

            <h2 style={{
                fontSize: 28, fontWeight: 800, color: '#eeeef5',
                letterSpacing: '-1px', lineHeight: 1.2, marginBottom: 12
            }}>
                I've read your document.<br />
                <span style={{
                    fontFamily: 'Instrument Serif, serif',
                    fontStyle: 'italic', fontWeight: 400,
                    color: accent.primary
                }}>What would you like to know?</span>
            </h2>

            <p style={{
                fontSize: 14, color: '#7c7c96', lineHeight: 1.65,
                fontWeight: 300, marginBottom: 32
            }}>{persona.expertise}</p>

            {/* Suggested questions */}
            <div>
                <div style={{
                    fontSize: 10, fontWeight: 600, color: '#3a3a50',
                    letterSpacing: '.08em', textTransform: 'uppercase',
                    marginBottom: 12
                }}>Suggested questions</div>
                <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                    {persona.suggested_questions.map((q, i) => (
                        <button key={i} onClick={() => onQuestion(q)}
                            style={{
                                width: '100%', textAlign: 'left',
                                padding: '12px 16px', borderRadius: 12,
                                border: '1px solid rgba(255,255,255,0.06)',
                                background: 'rgba(255,255,255,0.02)',
                                color: '#eeeef5', fontSize: 13, fontWeight: 400,
                                fontFamily: 'Geist, sans-serif', cursor: 'pointer',
                                display: 'flex', alignItems: 'center', gap: 10,
                                transition: 'all .15s ease'
                            }}
                            onMouseEnter={e => {
                                e.currentTarget.style.background = accent.light
                                e.currentTarget.style.borderColor = `${accent.primary}30`
                                e.currentTarget.style.color = '#eeeef5'
                            }}
                            onMouseLeave={e => {
                                e.currentTarget.style.background = 'rgba(255,255,255,0.02)'
                                e.currentTarget.style.borderColor = 'rgba(255,255,255,0.06)'
                            }}
                        >
                            <span style={{ color: accent.primary, flexShrink: 0 }}>→</span>
                            {q}
                        </button>
                    ))}
                </div>
            </div>
        </div>
    )
}

export default function Chat({ doc }) {
    const [messages, setMessages] = useState([])
    const [input, setInput] = useState('')
    const [loading, setLoading] = useState(false)
    const [sessionId, setSessionId] = useState(null)
    const [focused, setFocused] = useState(false)
    const [persona, setPersona] = useState(null)
    const [personaLoading, setPersonaLoading] = useState(false)
    const bottomRef = useRef()
    const inputRef = useRef()

    // Load persona when doc changes
    useEffect(() => {
        setMessages([])
        setSessionId(null)
        setPersona(null)
        loadPersona()
    }, [doc?.id])

    useEffect(() => {
        bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
    }, [messages, loading])

    const loadPersona = async () => {
        setPersonaLoading(true)
        try {
            const { data } = await getDocumentPersona(doc.id)
            setPersona(data)
        } catch {
            setPersona({
                assistant_name: 'Document Expert',
                domain: 'General Knowledge',
                expertise: 'I have read this document and can answer your questions.',
                suggested_questions: [
                    'What is this document about?',
                    'What are the main topics?',
                    'Summarize the key points',
                ],
                chat_placeholder: 'Ask anything about this document...',
                accent_color: 'purple',
                emoji: '📄'
            })
        }
        setPersonaLoading(false)
    }

    const accent = ACCENT_COLORS[persona?.accent_color] || ACCENT_COLORS.purple

    const send = async (questionOverride) => {
        const q = (questionOverride || input).trim()
        if (!q || loading) return
        setInput('')
        setMessages(prev => [...prev, { role: 'user', content: q }])
        setLoading(true)
        try {
            const { data } = await askQuestion({
                question: q, document_id: doc.id, session_id: sessionId
            })
            setSessionId(data.session_id)
            setMessages(prev => [...prev, {
                role: 'assistant', content: data.answer,
                confidence: data.confidence, sources: data.sources
            }])
        } catch (err) {
            setMessages(prev => [...prev, {
                role: 'assistant',
                content: err.response?.data?.detail || 'Something went wrong.',
                confidence: 'LOW', sources: []
            }])
        }
        setLoading(false)
        inputRef.current?.focus()
    }

    return (
        <div style={{
            display: 'flex', flexDirection: 'column',
            height: '100vh', background: '#060608', flex: 1, overflow: 'hidden'
        }}>

            {/* Header — persona-aware */}
            <div style={{
                padding: '12px 24px',
                background: 'rgba(13,13,18,0.95)',
                borderBottom: '1px solid rgba(255,255,255,0.05)',
                display: 'flex', alignItems: 'center', gap: 14, flexShrink: 0,
                backdropFilter: 'blur(12px)'
            }}>
                {persona ? (
                    <>
                        <div style={{
                            width: 36, height: 36, borderRadius: 10, flexShrink: 0,
                            background: `linear-gradient(135deg, ${accent.primary}99, ${accent.primary}44)`,
                            border: `1px solid ${accent.primary}30`,
                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                            fontSize: 18
                        }}>{persona.emoji}</div>
                        <div style={{ flex: 1, overflow: 'hidden' }}>
                            <div style={{
                                fontSize: 14, fontWeight: 700, color: '#eeeef5',
                                letterSpacing: '-0.3px'
                            }}>{persona.assistant_name}</div>
                            <div style={{ display: 'flex', gap: 10, marginTop: 2, alignItems: 'center' }}>
                                <span style={{ fontSize: 11, color: '#7c7c96' }}>{persona.domain}</span>
                                <span style={{ fontSize: 11, color: '#3a3a50' }}>·</span>
                                <span style={{ fontSize: 11, color: '#3a3a50' }}>
                                    {doc.total_pages}p · {doc.total_chunks} chunks
                                </span>
                                <div style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
                                    <div style={{
                                        width: 4, height: 4, borderRadius: '50%',
                                        background: '#22d3a0', boxShadow: '0 0 5px #22d3a0'
                                    }} />
                                    <span style={{ fontSize: 10, color: '#22d3a0' }}>Expert ready</span>
                                </div>
                            </div>
                        </div>
                    </>
                ) : (
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                        <div style={{
                            width: 36, height: 36, borderRadius: 10,
                            background: 'rgba(255,255,255,0.04)',
                            border: '1px solid rgba(255,255,255,0.06)',
                            animation: 'pulse 1.5s ease-in-out infinite'
                        }} />
                        <div>
                            <div style={{
                                width: 140, height: 12, borderRadius: 6,
                                background: 'rgba(255,255,255,0.06)', marginBottom: 6
                            }} />
                            <div style={{
                                width: 90, height: 9, borderRadius: 6,
                                background: 'rgba(255,255,255,0.04)'
                            }} />
                        </div>
                    </div>
                )}

                {/* Document name pill */}
                <div style={{
                    padding: '5px 12px', borderRadius: 20,
                    background: 'rgba(255,255,255,0.04)',
                    border: '1px solid rgba(255,255,255,0.06)',
                    fontSize: 11, color: '#7c7c96',
                    maxWidth: 200, overflow: 'hidden',
                    textOverflow: 'ellipsis', whiteSpace: 'nowrap',
                    flexShrink: 0
                }}>{doc.original_filename}</div>
            </div>

            {/* Messages area */}
            <div style={{ flex: 1, overflowY: 'auto', padding: '0 32px' }}>
                {personaLoading ? (
                    <div style={{
                        display: 'flex', flexDirection: 'column',
                        alignItems: 'center', justifyContent: 'center',
                        height: '100%', gap: 16
                    }}>
                        <div style={{
                            width: 48, height: 48, borderRadius: 14,
                            background: 'rgba(255,255,255,0.04)',
                            border: '1px solid rgba(255,255,255,0.06)',
                            display: 'flex', alignItems: 'center', justifyContent: 'center',
                            animation: 'pulse 1.5s ease-in-out infinite'
                        }}>
                            <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
                                <path d="M9 12h6M9 16h4M5 3h14a2 2 0 012 2v14a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2z"
                                    stroke="#6c63ff" strokeWidth="1.8" strokeLinecap="round" />
                            </svg>
                        </div>
                        <div style={{ textAlign: 'center' }}>
                            <div style={{ fontSize: 15, fontWeight: 600, color: '#eeeef5', marginBottom: 6 }}>
                                Analysing your document...
                            </div>
                            <div style={{ fontSize: 12, color: '#7c7c96', fontWeight: 300 }}>
                                Creating a personalised expert for you
                            </div>
                        </div>
                    </div>
                ) : messages.length === 0 && persona ? (
                    <PersonaCard
                        persona={persona}
                        accent={accent}
                        onQuestion={(q) => send(q)}
                    />
                ) : (
                    <div style={{ padding: '24px 0' }}>
                        {messages.map((m, i) =>
                            m.role === 'user'
                                ? <UserBubble key={i} content={m.content} accent={accent} />
                                : <AiBubble key={i} content={m.content}
                                    confidence={m.confidence} sources={m.sources} />
                        )}
                        {loading && <Typing accent={accent} />}
                        <div ref={bottomRef} />
                    </div>
                )}
            </div>

            {/* Input — domain-aware placeholder */}
            <div style={{
                padding: '14px 24px 18px', flexShrink: 0,
                background: 'rgba(13,13,18,0.95)',
                borderTop: '1px solid rgba(255,255,255,0.05)',
                backdropFilter: 'blur(12px)'
            }}>
                <div style={{
                    display: 'flex', gap: 10, maxWidth: 860, margin: '0 auto',
                    background: 'rgba(255,255,255,0.04)',
                    border: `1px solid ${focused
                        ? `${accent.primary}50`
                        : 'rgba(255,255,255,0.07)'}`,
                    borderRadius: 14, padding: '6px 6px 6px 18px',
                    transition: 'border-color .2s, box-shadow .2s',
                    boxShadow: focused ? `0 0 0 3px ${accent.glow}` : 'none'
                }}>
                    {/* Expert avatar in input */}
                    {persona && (
                        <div style={{
                            display: 'flex', alignItems: 'center',
                            paddingRight: 10,
                            borderRight: '1px solid rgba(255,255,255,0.06)',
                            marginRight: 2, fontSize: 16, flexShrink: 0
                        }}>{persona.emoji}</div>
                    )}

                    <input
                        ref={inputRef}
                        value={input}
                        onChange={e => setInput(e.target.value)}
                        onKeyDown={e => e.key === 'Enter' && !e.shiftKey && send()}
                        onFocus={() => setFocused(true)}
                        onBlur={() => setFocused(false)}
                        placeholder={persona?.chat_placeholder || 'Ask anything about this document...'}
                        disabled={loading || personaLoading}
                        style={{
                            flex: 1, background: 'none', border: 'none', outline: 'none',
                            color: '#eeeef5', fontSize: 14,
                            fontFamily: 'Geist, sans-serif', padding: '9px 0'
                        }}
                    />
                    <button onClick={() => send()} disabled={loading || !input.trim() || personaLoading}
                        style={{
                            padding: '9px 20px', borderRadius: 10, border: 'none',
                            cursor: loading || !input.trim() ? 'default' : 'pointer',
                            background: loading || !input.trim()
                                ? 'rgba(255,255,255,0.04)'
                                : `linear-gradient(135deg, ${accent.primary}, ${accent.primary}99)`,
                            color: loading || !input.trim() ? '#3a3a50' : 'white',
                            fontSize: 12, fontWeight: 700,
                            fontFamily: 'Geist, sans-serif',
                            transition: 'all .2s ease',
                            boxShadow: loading || !input.trim() ? 'none' : `0 2px 16px ${accent.glow}`
                        }}>
                        {loading ? '...' : 'Ask ↑'}
                    </button>
                </div>
                <p style={{
                    textAlign: 'center', fontSize: 10,
                    color: '#3a3a50', marginTop: 8, letterSpacing: '.04em'
                }}>
                    {persona
                        ? `${persona.assistant_name} · GPT-4o · RAG · Intellidoc`
                        : 'INTELLIDOC · GPT-4o · RAG'
                    }
                </p>
            </div>
        </div>
    )
}