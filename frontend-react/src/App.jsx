// src/App.jsx
import { useState, useEffect } from 'react'
import Login from './pages/Login'
import Chat from './pages/Chat'
import Dashboard from './pages/Dashboard'
import Sidebar from './components/Sidebar'
import { getDocuments } from './api/client'

export default function App() {
  const [user, setUser] = useState(() => {
    const stored = localStorage.getItem('user')
    return stored ? JSON.parse(stored) : null
  })
  const [docs, setDocs] = useState([])
  const [currentDoc, setCurrentDoc] = useState(null)

  const fetchDocs = async () => {
    try {
      const { data } = await getDocuments()
      setDocs(data)
    } catch {
      setDocs([])
    }
  }

  useEffect(() => {
    if (user) fetchDocs()
  }, [user])

  const handleLogin = (userData) => {
    setUser(userData)
  }

  const handleLogout = () => {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    setUser(null)
    setDocs([])
    setCurrentDoc(null)
  }

  const handleSelectDoc = (doc) => {
    setCurrentDoc(doc)
  }

  if (!user) {
    return <Login onLogin={handleLogin} />
  }

  return (
    <div className="flex h-screen bg-gray-950 overflow-hidden">
      <Sidebar
        docs={docs}
        onRefresh={fetchDocs}
        onSelectDoc={handleSelectDoc}
        currentDoc={currentDoc}
        user={user}
        onLogout={handleLogout}
      />
      <div className="flex-1 overflow-hidden">
        {currentDoc
          ? <Chat doc={currentDoc} />
          : <Dashboard docsCount={docs.length} />
        }
      </div>
    </div>
  )
}