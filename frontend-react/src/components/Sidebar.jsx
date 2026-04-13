import { useState, useRef } from 'react'
import { uploadDocument, deleteDocument } from '../api/client'

export default function Sidebar({ docs, onRefresh, onSelectDoc, currentDoc, user, onLogout }) {
  const [uploading, setUploading] = useState(false)
  const [msg, setMsg] = useState('')
  const [deletingId, setDeletingId] = useState(null)
  const fileRef = useRef()

  const handleUpload = async e => {
    const file = e.target.files[0]
    if (!file) return
    setUploading(true); setMsg('Uploading...')
    try {
      const fd = new FormData()
      fd.append('file', file)
      await uploadDocument(fd)
      setMsg('Processing...')
      setTimeout(() => { onRefresh(); setMsg('') }, 4000)
    } catch (err) {
      setMsg(err.response?.data?.detail || 'Failed')
      setTimeout(() => setMsg(''), 3000)
    }
    setUploading(false)
    e.target.value = ''
  }

  const handleDelete = async (e, id) => {
    e.stopPropagation()
    setDeletingId(id)
    try { await deleteDocument(id); onRefresh() }
    catch { alert('Delete failed') }
    setDeletingId(null)
  }

  const dot = { ready:'var(--green)', processing:'var(--amber)', error:'var(--red)' }

  return (
    <div style={{
      width:256, minWidth:256, height:'100vh',
      background:'var(--bg-1)', borderRight:'1px solid var(--line)',
      display:'flex', flexDirection:'column', overflow:'hidden'
    }}>

      {/* Brand */}
      <div style={{ padding:'20px 18px 16px', borderBottom:'1px solid var(--line)' }}>
        <div style={{ display:'flex', alignItems:'center', gap:9, marginBottom:16 }}>
          <div style={{
            width:28, height:28, borderRadius:8,
            background:'linear-gradient(135deg, var(--a1), var(--a2))',
            display:'flex', alignItems:'center', justifyContent:'center',
            boxShadow:'0 0 16px var(--a-glow)', flexShrink:0
          }}>
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none">
              <path d="M9 12h6M9 16h4M5 3h14a2 2 0 012 2v14a2 2 0 01-2 2H5a2 2 0 01-2-2V5a2 2 0 012-2z"
                stroke="white" strokeWidth="2.2" strokeLinecap="round"/>
            </svg>
          </div>
          <span className="serif" style={{ fontSize:17, color:'var(--t1)' }}>Intellidoc</span>
        </div>

        {/* User chip */}
        <div style={{
          display:'flex', alignItems:'center', gap:8,
          padding:'8px 10px', background:'var(--bg-2)',
          border:'1px solid var(--line)', borderRadius:10
        }}>
          <div style={{
            width:26, height:26, borderRadius:8, flexShrink:0,
            background:'linear-gradient(135deg, var(--a1), var(--a2))',
            display:'flex', alignItems:'center', justifyContent:'center',
            fontSize:11, fontWeight:700, color:'white'
          }}>{user?.username?.[0]?.toUpperCase()}</div>
          <div style={{ overflow:'hidden' }}>
            <div style={{ fontSize:12, fontWeight:600, color:'var(--t1)',
              overflow:'hidden', textOverflow:'ellipsis', whiteSpace:'nowrap' }}>
              {user?.username}
            </div>
            <div style={{ fontSize:10, color:'var(--t3)' }}>Free plan</div>
          </div>
          <button onClick={onLogout} title="Sign out"
            style={{
              marginLeft:'auto', background:'none', border:'none',
              cursor:'pointer', color:'var(--t3)', flexShrink:0,
              padding:3, borderRadius:5, transition:'color .15s'
            }}
            onMouseEnter={e => e.currentTarget.style.color = 'var(--red)'}
            onMouseLeave={e => e.currentTarget.style.color = 'var(--t3)'}
          >
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none">
              <path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4M16 17l5-5-5-5M21 12H9"
                stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
          </button>
        </div>
      </div>

      {/* Upload */}
      <div style={{ padding:'14px 14px 10px' }}>
        <button onClick={() => fileRef.current.click()} disabled={uploading}
          style={{
            width:'100%', padding:'10px 0',
            borderRadius:10, border:'1px dashed rgba(108,99,255,.3)',
            cursor: uploading ? 'wait' : 'pointer',
            background: uploading ? 'var(--bg-2)' : 'rgba(108,99,255,.05)',
            color: uploading ? 'var(--t3)' : 'var(--a2)',
            fontSize:12, fontWeight:600, fontFamily:'Geist, sans-serif',
            display:'flex', alignItems:'center', justifyContent:'center', gap:7,
            transition:'all .2s ease'
          }}
          onMouseEnter={e => !uploading && (e.currentTarget.style.background = 'rgba(108,99,255,.1)')}
          onMouseLeave={e => !uploading && (e.currentTarget.style.background = 'rgba(108,99,255,.05)')}
        >
          {uploading ? (
            <>
              <span style={{ width:4, height:4, borderRadius:'50%', background:'var(--a2)',
                animation:'pulse 1s ease infinite' }}/>
              Uploading...
            </>
          ) : (
            <>
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none">
                <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4M17 8l-5-5-5 5M12 3v12"
                  stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
              </svg>
              Upload document
            </>
          )}
        </button>
        <input ref={fileRef} type="file" accept=".pdf,.docx"
          onChange={handleUpload} style={{ display:'none' }}/>
        {msg && (
          <div style={{
            marginTop:7, fontSize:11, color:'var(--a2)', textAlign:'center',
            padding:'5px 10px', background:'rgba(108,99,255,.06)',
            borderRadius:7, border:'1px solid rgba(108,99,255,.12)'
          }}>{msg}</div>
        )}
      </div>

      {/* Library */}
      <div style={{ flex:1, overflowY:'auto', padding:'0 10px' }}>
        <div style={{
          display:'flex', alignItems:'center', justifyContent:'space-between',
          padding:'8px 6px 10px'
        }}>
          <span style={{ fontSize:9, fontWeight:600, color:'var(--t3)',
            letterSpacing:'.1em', textTransform:'uppercase' }}>
            Library · {docs.length}
          </span>
          <button onClick={onRefresh}
            style={{
              background:'none', border:'none', cursor:'pointer',
              color:'var(--t3)', fontSize:14, padding:'2px 4px',
              transition:'color .15s', fontFamily:'Geist, sans-serif'
            }}
            onMouseEnter={e => e.currentTarget.style.color = 'var(--t1)'}
            onMouseLeave={e => e.currentTarget.style.color = 'var(--t3)'}
          >↻</button>
        </div>

        {docs.length === 0 && (
          <div style={{ padding:'40px 16px', textAlign:'center',
            color:'var(--t3)', fontSize:12, lineHeight:1.8 }}>
            <div style={{ fontSize:24, marginBottom:8, opacity:.4 }}>📂</div>
            No documents yet
          </div>
        )}

        <div style={{ display:'flex', flexDirection:'column', gap:3 }}>
          {docs.map((doc, i) => {
            const isActive = currentDoc?.id === doc.id
            const isDel = deletingId === doc.id
            return (
              <div key={doc.id}
                onClick={() => doc.status === 'ready' && onSelectDoc(doc)}
                className="a-in"
                style={{
                  display:'flex', alignItems:'center', gap:9,
                  padding:'8px 10px', borderRadius:9,
                  cursor: doc.status === 'ready' ? 'pointer' : 'default',
                  background: isActive ? 'rgba(108,99,255,.1)' : 'transparent',
                  border:`1px solid ${isActive ? 'rgba(108,99,255,.2)' : 'transparent'}`,
                  transition:'all .15s ease',
                  opacity: isDel ? .3 : 1,
                  animationDelay:`${i*.04}s`
                }}
                onMouseEnter={e => {
                  if (!isActive) {
                    e.currentTarget.style.background = 'var(--bg-2)'
                    e.currentTarget.style.borderColor = 'var(--line)'
                  }
                  const btn = e.currentTarget.querySelector('.del')
                  if (btn) btn.style.opacity = '1'
                }}
                onMouseLeave={e => {
                  if (!isActive) {
                    e.currentTarget.style.background = 'transparent'
                    e.currentTarget.style.borderColor = 'transparent'
                  }
                  const btn = e.currentTarget.querySelector('.del')
                  if (btn) btn.style.opacity = '0'
                }}
              >
                <div style={{
                  width:5, height:5, borderRadius:'50%', flexShrink:0,
                  background: dot[doc.status] || dot.error,
                  boxShadow:`0 0 6px ${dot[doc.status] || dot.error}`
                }}/>
                <span style={{
                  flex:1, fontSize:12, fontWeight: isActive ? 500 : 400,
                  color: isActive ? 'var(--t1)' : 'var(--t2)',
                  overflow:'hidden', textOverflow:'ellipsis', whiteSpace:'nowrap'
                }} title={doc.original_filename}>
                  {doc.original_filename}
                </span>
                {doc.status === 'ready' && (
                  <button className="del"
                    onClick={e => handleDelete(e, doc.id)}
                    style={{
                      background:'none', border:'none', cursor:'pointer',
                      color:'var(--t3)', padding:3, borderRadius:5,
                      opacity:0, transition:'all .15s',
                      display:'flex', alignItems:'center', flexShrink:0
                    }}
                    onMouseEnter={e => e.currentTarget.style.color = 'var(--red)'}
                    onMouseLeave={e => e.currentTarget.style.color = 'var(--t3)'}
                  >
                    <svg width="12" height="12" viewBox="0 0 24 24" fill="none">
                      <path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6"
                        stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
                    </svg>
                  </button>
                )}
              </div>
            )
          })}
        </div>
      </div>

      {/* Footer */}
      <div style={{
        padding:'12px 14px', borderTop:'1px solid var(--line)',
        display:'flex', alignItems:'center', justifyContent:'space-between'
      }}>
        <span style={{ fontSize:10, color:'var(--t3)', letterSpacing:'.06em' }}>
          INTELLIDOC v1.0
        </span>
        <div style={{ display:'flex', gap:4, alignItems:'center' }}>
          <div style={{ width:5, height:5, borderRadius:'50%',
            background:'var(--green)', boxShadow:'0 0 6px var(--green)' }}/>
          <span style={{ fontSize:10, color:'var(--t3)' }}>API live</span>
        </div>
      </div>
    </div>
  )
}