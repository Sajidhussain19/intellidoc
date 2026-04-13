export default function Dashboard({ docsCount }) {
    const features = [
        { icon: '⚡', title: 'Instant answers', desc: 'GPT-4o reads your document and answers in under 5 seconds' },
        { icon: '📍', title: 'Exact citations', desc: 'Every answer includes page numbers so you can verify' },
        { icon: '🧠', title: 'Conversation memory', desc: 'Follow-up questions understand context from previous answers' },
        { icon: '🌐', title: 'Web fallback', desc: 'Questions outside the document are answered via web search' },
    ]

    return (
        <div className="grid-bg" style={{
            flex: 1, height: '100vh', overflowY: 'auto',
            display: 'flex', flexDirection: 'column',
            alignItems: 'center', justifyContent: 'center',
            padding: 48, position: 'relative'
        }}>

            {/* Center glow */}
            <div style={{
                position: 'absolute', width: 600, height: 600,
                borderRadius: '50%', top: '50%', left: '50%',
                transform: 'translate(-50%, -50%)',
                background: 'radial-gradient(circle, rgba(108,99,255,.06) 0%, transparent 65%)',
                pointerEvents: 'none'
            }} />

            <div style={{ maxWidth: 640, width: '100%', position: 'relative', zIndex: 1 }}
                className="a-up">

                {/* Hero */}
                <div style={{ textAlign: 'center', marginBottom: 52 }}>
                    <div className="tag" style={{ marginBottom: 20 }}>
                        <span style={{
                            width: 5, height: 5, borderRadius: '50%',
                            background: 'var(--green)', boxShadow: '0 0 5px var(--green)'
                        }} />
                        AI ready
                    </div>

                    <h1 style={{
                        fontSize: 48, fontWeight: 700, letterSpacing: '-2px',
                        lineHeight: 1.1, color: 'var(--t1)', marginBottom: 16
                    }}>
                        {docsCount > 0 ? (
                            <>Select a{' '}
                                <span className="serif" style={{ fontStyle: 'italic', color: 'var(--a2)' }}>
                                    document
                                </span>
                            </>
                        ) : (
                            <>Your documents,{' '}
                                <span className="serif" style={{ fontStyle: 'italic', color: 'var(--a2)' }}>
                                    answered
                                </span>
                            </>
                        )}
                    </h1>

                    <p style={{
                        fontSize: 16, color: 'var(--t2)', fontWeight: 300,
                        lineHeight: 1.6, maxWidth: 420, margin: '0 auto'
                    }}>
                        {docsCount > 0
                            ? 'Choose a document from your library to start a conversation'
                            : 'Upload any PDF or Word document and ask questions in plain English with exact page citations'
                        }
                    </p>
                </div>

                {/* Feature grid */}
                {docsCount === 0 && (
                    <div style={{
                        display: 'grid', gridTemplateColumns: '1fr 1fr',
                        gap: 12
                    }}>
                        {features.map((f, i) => (
                            <div key={f.title}
                                className="a-in"
                                style={{
                                    padding: '20px', borderRadius: 14,
                                    background: 'var(--bg-1)', border: '1px solid var(--line)',
                                    transition: 'border-color .2s ease',
                                    animationDelay: `${i * .08}s`
                                }}
                                onMouseEnter={e => e.currentTarget.style.borderColor = 'var(--line-2)'}
                                onMouseLeave={e => e.currentTarget.style.borderColor = 'var(--line)'}
                            >
                                <div style={{ fontSize: 22, marginBottom: 10 }}>{f.icon}</div>
                                <div style={{ fontSize: 13, fontWeight: 600, color: 'var(--t1)', marginBottom: 5 }}>
                                    {f.title}
                                </div>
                                <div style={{ fontSize: 12, color: 'var(--t3)', lineHeight: 1.5 }}>{f.desc}</div>
                            </div>
                        ))}
                    </div>
                )}

                {/* Tech badges */}
                <div style={{
                    display: 'flex', gap: 8, justifyContent: 'center',
                    marginTop: 36, flexWrap: 'wrap'
                }}>
                    {['GPT-4o', 'ChromaDB', 'RAG Pipeline', 'FastAPI', 'React'].map(t => (
                        <span key={t} className="tag">{t}</span>
                    ))}
                </div>
            </div>
        </div>
    )
}